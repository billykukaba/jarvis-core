"""Local speech and camera adapters.

Windows Speech synthesis and recognition are used when the operating system
already has them. Whisper, Piper, and a commercial model are not called.
Audio files and camera frames are deleted before the function returns.
Face boxes come from YuNet when its MIT-licensed model file is present.
General objects come from YOLOX-Nano (Megvii, Apache-2.0) when that file is present.
"""

from __future__ import annotations

import importlib.util
import io
import os
import shutil
import subprocess
import tempfile
import threading
import time
import wave
from array import array
from pathlib import Path
from typing import Any

_VOICES = {
    "fr": {
        "omni-claire": ("Microsoft Hortense Desktop", "female", False),
        "omni-neutre": ("Microsoft Hortense Desktop", "female", False),
        "omni-basse": ("Microsoft Hortense Desktop", "female", True),
    },
    "en": {
        "omni-claire": ("Microsoft Zira Desktop", "female", False),
        "omni-neutre": ("Microsoft Zira Desktop", "female", False),
        "omni-basse": ("Microsoft David Desktop", "male", False),
    },
}
_CULTURES = {"fr": "fr-FR", "en": "en-US"}
_YUNET = Path(__file__).with_name("models") / "face_detection_yunet_2023mar.onnx"
_YOLOX = Path(__file__).with_name("models") / "yolox_nano.onnx"
_YOLOX_SIZE = 416
_OBJECT_FLOOR = 0.3
_OBJECT_CERTAIN = 0.5
_OBJECT_NETS: dict[str, Any] = {}
_COCO = (
    "person", "bicycle", "car", "motorcycle", "airplane", "bus", "train", "truck", "boat",
    "traffic light", "fire hydrant", "stop sign", "parking meter", "bench", "bird", "cat", "dog",
    "horse", "sheep", "cow", "elephant", "bear", "zebra", "giraffe", "backpack", "umbrella",
    "handbag", "tie", "suitcase", "frisbee", "skis", "snowboard", "sports ball", "kite",
    "baseball bat", "baseball glove", "skateboard", "surfboard", "tennis racket", "bottle",
    "wine glass", "cup", "fork", "knife", "spoon", "bowl", "banana", "apple", "sandwich",
    "orange", "broccoli", "carrot", "hot dog", "pizza", "donut", "cake", "chair", "couch",
    "potted plant", "bed", "dining table", "toilet", "tv", "laptop", "mouse", "remote",
    "keyboard", "cell phone", "microwave", "oven", "toaster", "sink", "refrigerator",
    "book", "clock", "vase", "scissors", "teddy bear", "hair drier", "toothbrush",
)
_SPEECH: dict[str, Any] | None = None
_PLAYBACK: Path | None = None
_OCR: dict[str, Any] | None = None
_CAMERA = threading.Lock()

_SYNTH = r"""
Add-Type -AssemblyName System.Speech
[Console]::OutputEncoding = [System.Text.Encoding]::UTF8
$text = [System.IO.File]::ReadAllText($args[0], [System.Text.Encoding]::UTF8)
$synth = New-Object System.Speech.Synthesis.SpeechSynthesizer
$synth.SelectVoice($args[2])
$synth.Rate = [int]$args[3]
$synth.SetOutputToWaveFile($args[1])
$synth.Speak($text)
$synth.Dispose()
Write-Output "SYNTH_OK"
"""

_RECOGNIZE = r"""
Add-Type -AssemblyName System.Speech
[Console]::OutputEncoding = [System.Text.Encoding]::UTF8
$engine = New-Object System.Speech.Recognition.SpeechRecognitionEngine([System.Globalization.CultureInfo]::new($args[1]))
$engine.LoadGrammar((New-Object System.Speech.Recognition.DictationGrammar))
$engine.SetInputToWaveFile($args[0])
$result = $engine.Recognize()
$engine.Dispose()
if ($null -eq $result) { Write-Output "NONE" }
else {
  Write-Output ("TEXT " + ($result.Text -replace "[\r\n]", " "))
  Write-Output ("CONF " + $result.Confidence.ToString([System.Globalization.CultureInfo]::InvariantCulture))
}
"""

def speech_status() -> dict[str, Any]:
    global _SPEECH
    if _SPEECH is not None:
        return dict(_SPEECH)
    script = r"""
Add-Type -AssemblyName System.Speech
[Console]::OutputEncoding = [System.Text.Encoding]::UTF8
$synth = New-Object System.Speech.Synthesis.SpeechSynthesizer
foreach ($item in $synth.GetInstalledVoices()) {
  $info = $item.VoiceInfo
  Write-Output ("VOICE " + $info.Name)
}
$synth.Dispose()
foreach ($item in [System.Speech.Recognition.SpeechRecognitionEngine]::InstalledRecognizers()) {
  Write-Output ("RECO " + $item.Culture.Name)
}
"""
    try:
        output = _run(script, [], timeout=25)
    except (OSError, subprocess.TimeoutExpired):
        output = ""
    names = [line[6:] for line in output.splitlines() if line.startswith("VOICE ")]
    cultures = [line[5:] for line in output.splitlines() if line.startswith("RECO ")]
    _SPEECH = {
        "voices": names,
        "recognizers": cultures,
        "synthesis_connected": "Microsoft Hortense Desktop" in names,
        "recognition_connected": "fr-FR" in cultures,
        "engine_synthesis": "windows_sapi" if names else "",
        "engine_recognition": "windows_speech" if cultures else "",
        "whisper_connected": False,
        "piper_connected": False,
        "commercial_model": False,
        "olmo_connected": False,
    }
    return dict(_SPEECH)


def choose_voice(voice_id: str, language: str) -> dict[str, Any]:
    lang = language if language in _VOICES else "fr"
    selected = _VOICES[lang].get(voice_id) or _VOICES[lang]["omni-claire"]
    name, gender, substituted = selected
    return {
        "voice_name": name,
        "gender": gender,
        "language": lang,
        "culture": _CULTURES[lang],
        "substituted": substituted,
        "installed": name in speech_status()["voices"],
    }


def synthesize(text: str, *, voice_id: str = "omni-claire", language: str = "fr", rate: float = 1.0) -> dict[str, Any]:
    cleaned = " ".join(text.split())
    choice = choose_voice(voice_id, language)
    if not cleaned or not choice["installed"]:
        return {
            "audio_generated": False,
            "audio_written": False,
            "samples_retained": False,
            "engine": "windows_sapi",
            "reason": "empty" if not cleaned else "voice_absent",
            "voice": choice,
        }
    sapi_rate = max(-10, min(10, int(round((float(rate) - 1.0) * 10))))
    if choice["substituted"]:
        sapi_rate = max(-10, sapi_rate - 2)
    folder = Path(tempfile.mkdtemp(prefix="omni-voice-"))
    wav_path = folder / "speech.wav"
    text_path = folder / "speech.txt"
    try:
        text_path.write_text(cleaned, encoding="utf-8")
        output = _run(_SYNTH, [str(text_path), str(wav_path), choice["voice_name"], str(sapi_rate)], timeout=40)
        data = wav_path.read_bytes() if wav_path.exists() else b""
    except (OSError, subprocess.TimeoutExpired):
        output = ""
        data = b""
    finally:
        shutil.rmtree(folder, ignore_errors=True)
    info = describe_wav(data)
    generated = "SYNTH_OK" in output and info["valid"] and info["duration_ms"] > 0 and info["rms"] > 0
    return {
        "audio_generated": generated,
        "audio_written": False,
        "samples_retained": False,
        "engine": "windows_sapi",
        "voice": choice,
        "rate": rate,
        "sapi_rate": sapi_rate,
        "wav": data if generated else b"",
        "duration_ms": info["duration_ms"] if generated else 0,
        "rms": info["rms"] if generated else 0.0,
        "reason": "" if generated else "synthesis_failed",
    }


def transcribe_wav(data: bytes, *, language: str = "fr") -> dict[str, Any]:
    culture = _CULTURES.get(language, "fr-FR")
    if culture not in speech_status()["recognizers"] or not describe_wav(data)["valid"]:
        return _blank_transcript("wav", "recognizer_absent" if culture not in speech_status()["recognizers"] else "invalid_wav")
    folder = Path(tempfile.mkdtemp(prefix="omni-hear-"))
    wav_path = folder / "heard.wav"
    try:
        wav_path.write_bytes(data)
        output = _run(_RECOGNIZE, [str(wav_path), culture], timeout=40)
    except (OSError, subprocess.TimeoutExpired):
        output = ""
    finally:
        shutil.rmtree(folder, ignore_errors=True)
    return _parsed_transcript(output, source="wav")


def _wav_from_float(samples: Any, rate: int) -> bytes:
    buffer = io.BytesIO()
    with wave.open(buffer, "wb") as opened:
        opened.setnchannels(1)
        opened.setsampwidth(2)
        opened.setframerate(rate)
        pcm = array("h", (max(-32767, min(32767, int(float(item) * 32767))) for item in samples))
        opened.writeframes(pcm.tobytes())
    return buffer.getvalue()


def capture_microphone(seconds: float = 1.0) -> dict[str, Any]:
    """Record the default input. Never waits forever on device discovery or capture."""
    try:
        import numpy as np
        import sounddevice as sd
    except ImportError:
        return {"opened": False, "reason": "sounddevice_absent", "wav": b"", "retry": False, "samples_retained": False}
    duration = max(0.4, min(4.0, float(seconds)))
    # Keep the whole call under ~7 s so callers that assert < 8 s still get a precise error.
    budget = 6.5
    started = time.perf_counter()
    probed: dict[str, Any] = {}

    def discover() -> None:
        try:
            probed["devices"] = sd.query_devices()
            probed["default_in"] = sd.default.device[0]
        except Exception as exc:
            probed["error"] = f"{type(exc).__name__}: {exc}"

    finder = threading.Thread(target=discover, daemon=True)
    finder.start()
    finder.join(min(2.0, budget))
    if finder.is_alive() or "error" in probed:
        return {
            "opened": False,
            "reason": "device_query_failed",
            "detail": probed.get("error") or "query_timeout",
            "wav": b"",
            "retry": True,
            "samples_retained": False,
        }
    devices = probed["devices"]
    default_in = probed["default_in"]
    if not isinstance(default_in, int) or default_in < 0 or default_in >= len(devices):
        return {"opened": False, "reason": "no_input_device", "wav": b"", "retry": True, "samples_retained": False}
    device = devices[default_in]
    name = str(device["name"])
    if int(device["max_input_channels"]) < 1:
        return {"opened": False, "reason": "no_input_device", "device": name, "wav": b"", "retry": True, "samples_retained": False}
    rate = 16000
    frames = int(rate * duration)
    box: dict[str, Any] = {}
    remaining = budget - (time.perf_counter() - started)
    if remaining < 0.5:
        return {"opened": False, "reason": "microphone_timeout", "device": name, "wav": b"", "retry": True, "samples_retained": False}

    def grab() -> None:
        try:
            recorded = sd.rec(frames, samplerate=rate, channels=1, dtype="float32", device=default_in)
            sd.wait()
            box["samples"] = np.asarray(recorded, dtype="float32").reshape(-1)
        except Exception as exc:
            box["error"] = f"{type(exc).__name__}: {exc}"

    worker = threading.Thread(target=grab, daemon=True)
    worker.start()
    worker.join(min(duration + 3, remaining))
    if worker.is_alive():
        try:
            sd.stop()
        except Exception:
            pass
        return {"opened": False, "reason": "microphone_timeout", "device": name, "wav": b"", "retry": True, "samples_retained": False}
    if "error" in box:
        return {"opened": False, "reason": "microphone_failed", "detail": box["error"], "device": name, "wav": b"", "retry": True, "samples_retained": False}
    samples = box["samples"]
    rms = float(np.sqrt(np.mean(np.square(samples)))) if len(samples) else 0.0
    speech = rms >= 0.02
    return {
        "opened": True,
        "device": name,
        "rms": round(rms, 4),
        "speech": speech,
        "silence": not speech,
        "wav": _wav_from_float(samples, rate),
        "samples_retained": False,
        "audio_written": False,
        "retry": False,
    }


def listen_microphone(*, language: str = "fr", timeout_ms: int = 1500) -> dict[str, Any]:
    culture = _CULTURES.get(language, "fr-FR")
    if culture not in speech_status()["recognizers"]:
        return _blank_transcript("microphone", "recognizer_absent")
    captured = capture_microphone(max(400, min(4000, int(timeout_ms))) / 1000)
    if not captured["opened"]:
        blank = _blank_transcript("microphone", str(captured["reason"]), detail=str(captured.get("detail") or ""))
        blank["device"] = captured.get("device", "")
        blank["retry"] = bool(captured.get("retry"))
        blank["speech"] = False
        blank["silence"] = False
        return blank
    if not captured["speech"]:
        quiet = _blank_transcript("microphone", "silence")
        quiet["device"] = captured["device"]
        quiet["speech"] = False
        quiet["silence"] = True
        quiet["rms"] = captured["rms"]
        quiet["retry"] = True
        return quiet
    heard = transcribe_wav(captured["wav"], language=language)
    heard["source"] = "microphone"
    heard["transcript_from_microphone"] = bool(heard["transcript_produced"])
    heard["transcript_from_audio_model"] = bool(heard["transcript_produced"])
    heard["device"] = captured["device"]
    heard["speech"] = True
    heard["silence"] = False
    heard["rms"] = captured["rms"]
    heard["samples_retained"] = False
    heard["audio_written"] = False
    heard["retry"] = not heard["transcript_produced"]
    return heard


def visemes_for_wav(data: bytes, text: str) -> dict[str, Any]:
    info = describe_wav(data)
    if not info["valid"] or not info["samples"]:
        return {"visemes": [], "timeline": [], "from_waveform": False, "duration_ms": 0}
    window = max(1, int(info["rate"] * 0.04))
    letters = [mark for mark in _letter_marks(text) if mark != "rest"]
    cursor = 0
    peak = 0.0
    energies: list[float] = []
    samples = info["samples"]
    for start in range(0, len(samples), window):
        chunk = samples[start : start + window]
        energy = (sum(item * item for item in chunk) / len(chunk)) ** 0.5
        energies.append(energy)
        peak = max(peak, energy)
    visemes: list[str] = []
    timeline: list[dict[str, Any]] = []
    for index, energy in enumerate(energies):
        openness = 0.0 if peak <= 0.002 else min(1.0, energy / peak)
        if openness < 0.12 or not letters:
            mark = "rest"
        else:
            mark = letters[min(cursor, len(letters) - 1)]
            if cursor < len(letters) - 1:
                cursor += 1
        visemes.append(mark)
        timeline.append({
            "t_ms": round(index * window / info["rate"] * 1000, 1),
            "openness": round(openness, 3),
            "viseme": mark,
        })
    return {
        "visemes": visemes or ["rest"],
        "timeline": timeline,
        "from_waveform": True,
        "duration_ms": info["duration_ms"],
    }


def describe_wav(data: bytes) -> dict[str, Any]:
    if len(data) < 44 or not data.startswith(b"RIFF") or data[8:12] != b"WAVE":
        return {"valid": False, "duration_ms": 0, "rms": 0.0, "rate": 0, "samples": []}
    try:
        with wave.open(io.BytesIO(data)) as opened:
            rate = opened.getframerate()
            channels = opened.getnchannels()
            width = opened.getsampwidth()
            frames = opened.readframes(opened.getnframes())
    except (wave.Error, EOFError):
        return {"valid": False, "duration_ms": 0, "rms": 0.0, "rate": 0, "samples": []}
    if width != 2 or rate <= 0 or channels <= 0:
        return {"valid": False, "duration_ms": 0, "rms": 0.0, "rate": rate, "samples": []}
    pcm = array("h")
    pcm.frombytes(frames[: len(frames) - (len(frames) % 2)])
    if channels > 1:
        pcm = array("h", pcm[::channels])
    samples = [item / 32768 for item in pcm]
    if not samples:
        return {"valid": False, "duration_ms": 0, "rms": 0.0, "rate": rate, "samples": []}
    rms = (sum(item * item for item in samples) / len(samples)) ** 0.5
    return {
        "valid": True,
        "duration_ms": round(len(samples) / rate * 1000, 1),
        "rms": round(rms, 4),
        "rate": rate,
        "samples": samples,
    }


def _tesseract_exe() -> str | None:
    found = shutil.which("tesseract")
    if found:
        return found
    program = os.environ.get("PROGRAMFILES", r"C:\Program Files")
    candidate = Path(program) / "Tesseract-OCR" / "tesseract.exe"
    return str(candidate) if candidate.is_file() else None


def _tessdata_dir() -> Path | None:
    local = Path(os.environ.get("LOCALAPPDATA", "")) / "omni-tesseract" / "tessdata"
    if (local / "fra.traineddata").is_file() and (local / "eng.traineddata").is_file():
        return local
    return None


def ocr_status() -> dict[str, Any]:
    global _OCR
    if _OCR is not None:
        return dict(_OCR)
    exe = _tesseract_exe()
    if exe is None or importlib.util.find_spec("pytesseract") is None:
        _OCR = {
            "connected": False,
            "languages": [],
            "reason": "tesseract_absent" if exe is None else "pytesseract_absent",
            "executable": exe or "",
            "version": "",
        }
        return dict(_OCR)
    tessdata = _tessdata_dir()
    if tessdata is not None:
        os.environ["TESSDATA_PREFIX"] = str(tessdata)
    try:
        import pytesseract

        pytesseract.pytesseract.tesseract_cmd = exe
        completed = subprocess.run([exe, "--version"], capture_output=True, timeout=15, check=False)
        version_line = completed.stdout.decode("utf-8", errors="replace").splitlines()
        languages = sorted(pytesseract.get_languages(config=""))
    except (OSError, subprocess.TimeoutExpired, Exception):
        # A transient probe failure must not freeze OCR as permanently absent.
        return {
            "connected": False,
            "languages": [],
            "reason": "ocr_probe_failed",
            "executable": exe,
            "version": "",
        }
    ready = "fra" in languages and "eng" in languages
    _OCR = {
        "connected": ready,
        "languages": languages,
        "reason": "" if ready else "language_missing",
        "executable": exe,
        "version": version_line[0] if version_line else "",
    }
    return dict(_OCR)


def read_text(image: bytes) -> dict[str, Any]:
    status = ocr_status()
    if not status["connected"]:
        return {
            "connected": False,
            "text": "",
            "confidence": None,
            "words": [],
            "languages": status["languages"],
            "reason": status["reason"],
            "error": False,
            "invented": False,
            "source": "",
            "image_retained": False,
        }
    if not image:
        return _ocr_error("empty_image")
    try:
        import pytesseract
        from PIL import Image
        from pytesseract import Output

        pytesseract.pytesseract.tesseract_cmd = status["executable"]
        with Image.open(io.BytesIO(image)) as opened:
            opened.load()
            data = pytesseract.image_to_data(opened, lang="fra+eng", output_type=Output.DICT)
    except Exception as exc:
        return _ocr_error("ocr_failed", detail=type(exc).__name__)
    words: list[dict[str, Any]] = []
    for raw, score in zip(data.get("text", []), data.get("conf", [])):
        token = str(raw).strip()
        if not token:
            continue
        try:
            confidence = float(score)
        except (TypeError, ValueError):
            continue
        if confidence < 0:
            continue
        words.append({"text": token, "confidence": round(confidence, 1)})
    mean = round(sum(item["confidence"] for item in words) / len(words), 1) if words else None
    return {
        "connected": True,
        "text": " ".join(item["text"] for item in words).strip(),
        "confidence": mean,
        "words": words,
        "languages": ["eng", "fra"],
        "reason": "",
        "error": False,
        "invented": False,
        "source": "tesseract",
        "image_retained": False,
    }


def _ocr_error(reason: str, detail: str = "") -> dict[str, Any]:
    return {
        "connected": True,
        "text": "",
        "confidence": None,
        "words": [],
        "languages": ["eng", "fra"],
        "reason": reason,
        "detail": detail,
        "error": True,
        "invented": False,
        "source": "",
        "image_retained": False,
    }


def face_status() -> dict[str, Any]:
    return {
        "connected": _YUNET.is_file() and importlib.util.find_spec("cv2") is not None,
        "source": "yunet",
        "categories": ["face"],
    }


def object_status(model_path: Path | None = None) -> dict[str, Any]:
    path = Path(model_path) if model_path is not None else _YOLOX
    opencv = importlib.util.find_spec("cv2") is not None
    present = path.is_file()
    connected = present and opencv
    return {
        "connected": connected,
        "source": "yolox_nano" if connected else "",
        "license": "Apache-2.0" if connected else "",
        "path": str(path) if present else "",
        "size_bytes": path.stat().st_size if present else 0,
        "categories": list(_COCO) if connected else [],
        "reason": "" if connected else ("opencv_absent" if not opencv else "model_absent"),
        "message": "" if connected else "Le détecteur d'objets n'est pas disponible.",
        "input_size": _YOLOX_SIZE if connected else 0,
    }


def detect_objects(image: bytes, model_path: Path | None = None) -> dict[str, Any]:
    """Name only boxes the installed model scores. YuNet is not consulted."""
    status = object_status(model_path)
    if not status["connected"]:
        return _object_result(False, status["reason"], status["message"])
    if not image:
        return _object_result(True, "empty_image", "", error=True)
    path = Path(model_path) if model_path is not None else _YOLOX
    try:
        import cv2
        import numpy as np

        frame = cv2.imdecode(np.frombuffer(image, dtype=np.uint8), cv2.IMREAD_COLOR)
        if frame is None:
            return _object_result(True, "unreadable_image", "", error=True)
        height, width = frame.shape[:2]
        ratio = min(_YOLOX_SIZE / height, _YOLOX_SIZE / width)
        resized = cv2.resize(frame, (max(1, int(width * ratio)), max(1, int(height * ratio))))
        canvas = np.full((_YOLOX_SIZE, _YOLOX_SIZE, 3), 114, dtype=np.uint8)
        canvas[: resized.shape[0], : resized.shape[1]] = resized
        blob = np.ascontiguousarray(canvas.transpose(2, 0, 1)[None], dtype=np.float32)
        net = _object_net(path)
        net.setInput(blob)
        raw = net.forward()
    except Exception:
        return _object_result(True, "inference_failed", "", error=True)
    rows = np.asarray(raw)
    if rows.ndim == 3:
        rows = rows[0]
    if rows.ndim != 2 or rows.shape[1] != 85:
        return _object_result(True, "unexpected_output", "", error=True)
    objects = _yolox_boxes(rows, ratio, width, height)
    return {
        "connected": True,
        "objects": objects,
        "invented": False,
        "error": False,
        "reason": "",
        "message": "",
        "source": "yolox_nano",
        "license": "Apache-2.0",
        "image_retained": False,
        "stored": False,
    }


def _object_net(path: Path) -> Any:
    import cv2

    key = str(path.resolve())
    cached = _OBJECT_NETS.get(key)
    if cached is not None:
        return cached
    net = cv2.dnn.readNetFromONNX(str(path))
    net.setPreferableBackend(cv2.dnn.DNN_BACKEND_OPENCV)
    net.setPreferableTarget(cv2.dnn.DNN_TARGET_CPU)
    _OBJECT_NETS[key] = net
    return net


def _yolox_boxes(rows: Any, ratio: float, width: int, height: int) -> list[dict[str, Any]]:
    import numpy as np

    grids = []
    expanded = []
    for stride in (8, 16, 32):
        cells = _YOLOX_SIZE // stride
        xv, yv = np.meshgrid(np.arange(cells), np.arange(cells))
        grids.append(np.stack((xv, yv), 2).reshape(-1, 2))
        expanded.append(np.full((cells * cells, 1), stride))
    grid = np.concatenate(grids, 0)
    stride = np.concatenate(expanded, 0)
    if len(grid) != len(rows):
        return []
    decoded = rows.copy()
    decoded[:, 0:2] = (decoded[:, 0:2] + grid) * stride
    decoded[:, 2:4] = np.exp(np.clip(decoded[:, 2:4], -20, 8)) * stride
    class_ids = np.argmax(decoded[:, 5:], axis=1)
    class_scores = decoded[np.arange(len(decoded)), class_ids + 5]
    confidence = decoded[:, 4] * class_scores
    chosen = np.flatnonzero(confidence >= _OBJECT_FLOOR)
    boxes: list[list[float]] = []
    scores: list[float] = []
    labels: list[int] = []
    for index in chosen:
        cx, cy, box_w, box_h = decoded[index, :4]
        left = (float(cx) - float(box_w) / 2) / ratio
        top = (float(cy) - float(box_h) / 2) / ratio
        box_width = float(box_w) / ratio
        box_height = float(box_h) / ratio
        left = min(max(left, 0.0), float(width))
        top = min(max(top, 0.0), float(height))
        box_width = min(box_width, float(width) - left)
        box_height = min(box_height, float(height) - top)
        if box_width < 1 or box_height < 1:
            continue
        boxes.append([left, top, box_width, box_height])
        scores.append(float(confidence[index]))
        labels.append(int(class_ids[index]))
    kept = _nms(boxes, scores, 0.45)
    objects = []
    for index in kept:
        score = round(scores[index], 3)
        label = labels[index]
        if label < 0 or label >= len(_COCO):
            continue
        left, top, box_width, box_height = boxes[index]
        objects.append({
            "category": _COCO[label],
            "score": score,
            "certain": score >= _OBJECT_CERTAIN,
            "x": int(left),
            "y": int(top),
            "width": int(box_width),
            "height": int(box_height),
            "source": "yolox_nano",
        })
    objects.sort(key=lambda item: item["score"], reverse=True)
    return objects


def _nms(boxes: list[list[float]], scores: list[float], threshold: float) -> list[int]:
    order = sorted(range(len(scores)), key=lambda index: scores[index], reverse=True)
    kept: list[int] = []
    while order:
        current = order.pop(0)
        kept.append(current)
        order = [index for index in order if _iou(boxes[current], boxes[index]) < threshold]
    return kept


def _iou(left: list[float], right: list[float]) -> float:
    ax, ay, aw, ah = left
    bx, by, bw, bh = right
    x1 = max(ax, bx)
    y1 = max(ay, by)
    x2 = min(ax + aw, bx + bw)
    y2 = min(ay + ah, by + bh)
    inter = max(0.0, x2 - x1) * max(0.0, y2 - y1)
    union = aw * ah + bw * bh - inter
    if union <= 0:
        return 0.0
    return inter / union


def _object_result(connected: bool, reason: str, message: str, *, error: bool = False) -> dict[str, Any]:
    return {
        "connected": connected,
        "objects": [],
        "invented": False,
        "error": error,
        "reason": reason,
        "message": message,
        "source": "yolox_nano" if connected else "",
        "license": "Apache-2.0" if connected else "",
        "image_retained": False,
        "stored": False,
    }


def detect_faces(image: bytes) -> dict[str, Any]:
    if not image or not _YUNET.is_file():
        return {"connected": False, "objects": [], "invented": False}
    try:
        import cv2
        import numpy as np
    except ImportError:
        return {"connected": False, "objects": [], "invented": False}
    try:
        frame = cv2.imdecode(np.frombuffer(image, dtype=np.uint8), cv2.IMREAD_COLOR)
        if frame is None:
            return {"connected": True, "objects": [], "invented": False, "readable": False}
        height, width = frame.shape[:2]
        if width < 10 or height < 10:
            return {"connected": True, "objects": [], "invented": False, "readable": True}
        detector = cv2.FaceDetectorYN.create(str(_YUNET), "", (width, height), 0.9, 0.3, 5000)
        _retval, found = detector.detect(frame)
    except Exception:
        return {"connected": False, "objects": [], "invented": False}
    objects = []
    if found is not None:
        for row in found:
            objects.append({
                "category": "face",
                "x": int(row[0]),
                "y": int(row[1]),
                "width": int(row[2]),
                "height": int(row[3]),
                "score": round(float(row[-1]), 3),
                "source": "yunet",
            })
    return {"connected": True, "objects": objects, "invented": False, "readable": True}


def capture_frame(timeout_s: float = 4.0) -> dict[str, Any]:
    try:
        import cv2
    except ImportError:
        return {"opened": False, "reason": "opencv_absent", "png": b"", "stored": False}
    import threading

    box: dict[str, Any] = {}

    def grab() -> None:
        if not _CAMERA.acquire(timeout=timeout_s):
            box["opened"] = False
            box["reason"] = "camera_busy"
            return
        camera = None
        try:
            camera = cv2.VideoCapture(0, cv2.CAP_DSHOW)
            if not camera.isOpened():
                box["opened"] = False
                box["reason"] = "camera_unavailable"
                return
            ok, frame = camera.read()
            if not ok or frame is None:
                box["opened"] = True
                box["reason"] = "no_frame"
                return
            ok, encoded = cv2.imencode(".png", frame)
            box["opened"] = bool(ok)
            box["png"] = encoded.tobytes() if ok else b""
            box["width"] = int(frame.shape[1])
            box["height"] = int(frame.shape[0])
            box["reason"] = "" if ok else "encode_failed"
        except Exception:
            box["opened"] = False
            box["reason"] = "camera_unavailable"
        finally:
            if camera is not None:
                camera.release()
            _CAMERA.release()

    worker = threading.Thread(target=grab, daemon=True)
    worker.start()
    worker.join(timeout_s)
    if worker.is_alive():
        return {"opened": False, "reason": "camera_timeout", "png": b"", "stored": False}
    box.setdefault("png", b"")
    box["stored"] = False
    return box


def watch_camera(frames: int = 3, interval_s: float = 0.35, max_edge: int = 320) -> dict[str, Any]:
    try:
        import cv2
    except ImportError:
        return {"opened": False, "reason": "opencv_absent", "frames": [], "continuous": False, "video_realtime": False, "stored": False}
    count = max(1, min(4, int(frames)))
    pause = max(0.05, min(1.0, float(interval_s)))
    if not _CAMERA.acquire(timeout=2.0):
        return {"opened": False, "reason": "camera_busy", "frames": [], "continuous": False, "video_realtime": False, "stored": False}
    camera = None
    shots: list[dict[str, Any]] = []
    started = time.perf_counter()
    try:
        camera = cv2.VideoCapture(0, cv2.CAP_DSHOW)
        if not camera.isOpened():
            return {"opened": False, "reason": "camera_unavailable", "frames": [], "continuous": False, "video_realtime": False, "stored": False}
        for index in range(count):
            ok, frame = camera.read()
            if not ok or frame is None:
                break
            height, width = frame.shape[:2]
            edge = max(height, width)
            if edge > max_edge:
                scale = max_edge / edge
                frame = cv2.resize(frame, (max(1, int(width * scale)), max(1, int(height * scale))))
                height, width = frame.shape[:2]
            encoded_ok, encoded = cv2.imencode(".png", frame)
            png = encoded.tobytes() if encoded_ok else b""
            faces = detect_faces(png) if png else {"objects": [], "connected": False}
            shots.append({
                "index": index,
                "t_ms": round((time.perf_counter() - started) * 1000, 1),
                "width": int(width),
                "height": int(height),
                "faces": faces.get("objects") or [],
                "face_detection_connected": bool(faces.get("connected")),
                "invented": False,
            })
            if index + 1 < count:
                time.sleep(pause)
    finally:
        if camera is not None:
            camera.release()
        _CAMERA.release()
    continuous = len(shots) >= 2 and shots[-1]["t_ms"] > shots[0]["t_ms"]
    return {
        "opened": bool(shots),
        "reason": "" if shots else "no_frame",
        "frames": shots,
        "continuous": continuous,
        "video_realtime": continuous,
        "interval_s": pause,
        "max_edge": max_edge,
        "stored": False,
        "image_bytes_stored": False,
    }


def purge_playback() -> dict[str, Any]:
    global _PLAYBACK
    stopped = False
    try:
        import winsound

        winsound.PlaySound(None, winsound.SND_PURGE)
        stopped = True
    except (OSError, RuntimeError):
        stopped = False
    folder = _PLAYBACK
    _PLAYBACK = None
    if folder is not None:
        shutil.rmtree(folder, ignore_errors=True)
    return {"audio_stopped": stopped, "playback_removed": folder is None or not folder.exists(), "samples_retained": False}


def play_wav(data: bytes) -> dict[str, Any]:
    global _PLAYBACK
    if not describe_wav(data)["valid"]:
        return {"played": False, "reason": "invalid_wav", "audio_written": False}
    purge_playback()
    folder = Path(tempfile.mkdtemp(prefix="omni-play-"))
    path = folder / "speech.wav"
    path.write_bytes(data)
    try:
        import winsound

        winsound.PlaySound(str(path), winsound.SND_FILENAME | winsound.SND_ASYNC | winsound.SND_NODEFAULT)
    except (OSError, RuntimeError) as exc:
        shutil.rmtree(folder, ignore_errors=True)
        return {"played": False, "reason": f"{type(exc).__name__}: {exc}", "audio_written": False}
    _PLAYBACK = folder
    return {"played": True, "audio_written": False, "samples_retained": False}


def _letter_marks(text: str) -> list[str]:
    vowels = {"a": "A", "e": "E", "i": "I", "o": "O", "u": "U", "y": "I"}
    consonants = {
        "b": "M", "m": "M", "p": "M", "f": "F", "v": "F", "l": "L",
        "c": "S", "s": "S", "z": "S", "d": "T", "n": "T", "t": "T",
        "r": "R", "g": "K", "k": "K", "q": "K", "j": "J", "w": "U",
    }
    marks = ["rest"]
    for char in text.lower():
        if char in vowels:
            marks.append(vowels[char])
        elif char in consonants:
            marks.append(consonants[char])
        elif char in ",.;!?":
            marks.append("rest")
    marks.append("rest")
    return marks


def _parsed_transcript(output: str, *, source: str) -> dict[str, Any]:
    text = ""
    confidence = 0.0
    for line in output.splitlines():
        if line.startswith("TEXT "):
            text = line[5:].strip()
        elif line.startswith("CONF "):
            try:
                confidence = float(line[5:])
            except ValueError:
                confidence = 0.0
    produced = bool(text)
    return {
        "transcript": text,
        "transcript_produced": produced,
        "confidence": confidence,
        "source": source,
        "transcript_from_microphone": source == "microphone" and produced,
        "transcript_from_audio_model": produced and source in {"wav", "microphone"},
        "engine": "windows_speech",
        "invented": False,
        "samples_retained": False,
        "audio_written": False,
        "reason": "" if produced else "no_speech",
    }


def _blank_transcript(source: str, reason: str, detail: str = "") -> dict[str, Any]:
    return {
        "transcript": "",
        "transcript_produced": False,
        "confidence": 0.0,
        "source": source,
        "transcript_from_microphone": False,
        "transcript_from_audio_model": False,
        "engine": "windows_speech",
        "invented": False,
        "samples_retained": False,
        "audio_written": False,
        "reason": reason,
        "detail": detail,
    }


def _run(script: str, args: list[str], *, timeout: float) -> str:
    folder = Path(tempfile.mkdtemp(prefix="omni-ps-"))
    path = folder / "sense.ps1"
    path.write_text(script, encoding="utf-8")
    try:
        completed = subprocess.run(
            ["powershell", "-NoProfile", "-ExecutionPolicy", "Bypass", "-File", str(path), *args],
            capture_output=True,
            timeout=timeout,
            check=False,
        )
    finally:
        shutil.rmtree(folder, ignore_errors=True)
    return completed.stdout.decode("utf-8", errors="replace")
