import hashlib
import io
import json
import struct

from fastapi import APIRouter, File, Form, HTTPException, UploadFile
from fastapi.responses import JSONResponse, StreamingResponse
from PIL import Image, UnidentifiedImageError


router = APIRouter(prefix="/api/steganography", tags=["steganography"])

MAGIC = "WHISPER_STEGO_V1"


def password_fingerprint(password: str) -> str:
    return hashlib.sha256(password.encode("utf-8")).hexdigest()


def bytes_to_bits(data: bytes) -> list[int]:
    return [(byte >> bit) & 1 for byte in data for bit in range(7, -1, -1)]


def bits_to_bytes(bits: list[int]) -> bytes:
    output = bytearray()
    for i in range(0, len(bits), 8):
        byte = 0
        for bit in bits[i:i + 8]:
            byte = (byte << 1) | bit
        output.append(byte)
    return bytes(output)


async def read_image(upload: UploadFile) -> Image.Image:
    if not upload.content_type or not upload.content_type.startswith("image/"):
        raise HTTPException(status_code=400, detail="只支持图像文件")

    try:
        content = await upload.read()
        if not content:
            raise HTTPException(status_code=400, detail="图像文件为空")
        return Image.open(io.BytesIO(content)).convert("RGBA")
    except UnidentifiedImageError as exc:
        raise HTTPException(status_code=400, detail="无法识别图像文件") from exc


@router.post("/embed")
async def embed_message(
    image: UploadFile = File(...),
    secret_message: str = Form(...),
    password: str = Form(...),
):
    if not secret_message:
        raise HTTPException(status_code=400, detail="秘密信息不能为空")
    if not password:
        raise HTTPException(status_code=400, detail="密码不能为空")

    img = await read_image(image)
    pixels = list(img.getdata())
    payload = json.dumps(
        {
            "magic": MAGIC,
            "password": password_fingerprint(password),
            "message": secret_message,
        },
        ensure_ascii=False,
        separators=(",", ":"),
    ).encode("utf-8")
    encoded = struct.pack(">I", len(payload)) + payload
    bits = bytes_to_bits(encoded)

    capacity = len(pixels) * 3
    if len(bits) > capacity:
        raise HTTPException(status_code=400, detail="图像容量不足，无法嵌入该信息")

    bit_index = 0
    output_pixels = []
    for red, green, blue, alpha in pixels:
        channels = [red, green, blue]
        for channel_index in range(3):
            if bit_index < len(bits):
                channels[channel_index] = (channels[channel_index] & 0xFE) | bits[bit_index]
                bit_index += 1
        output_pixels.append((*channels, alpha))

    output = Image.new("RGBA", img.size)
    output.putdata(output_pixels)
    buffer = io.BytesIO()
    output.save(buffer, format="PNG")
    buffer.seek(0)

    return StreamingResponse(
        buffer,
        media_type="image/png",
        headers={"Content-Disposition": "attachment; filename=whisper-steganography.png"},
    )


@router.post("/extract")
async def extract_message(
    image: UploadFile = File(...),
    password: str = Form(...),
):
    if not password:
        raise HTTPException(status_code=400, detail="密码不能为空")

    img = await read_image(image)
    bits = []
    for red, green, blue, _alpha in img.getdata():
        bits.extend([red & 1, green & 1, blue & 1])

    if len(bits) < 32:
        raise HTTPException(status_code=400, detail="图像中没有可提取的信息")

    payload_length = struct.unpack(">I", bits_to_bytes(bits[:32]))[0]
    payload_bit_length = payload_length * 8
    if payload_length <= 0 or 32 + payload_bit_length > len(bits):
        raise HTTPException(status_code=400, detail="图像中没有有效的隐藏信息")

    try:
        payload = json.loads(bits_to_bytes(bits[32:32 + payload_bit_length]).decode("utf-8"))
    except (UnicodeDecodeError, json.JSONDecodeError) as exc:
        raise HTTPException(status_code=400, detail="隐藏信息格式无效") from exc

    if payload.get("magic") != MAGIC:
        raise HTTPException(status_code=400, detail="图像中没有 Whisper 隐写信息")
    if payload.get("password") != password_fingerprint(password):
        raise HTTPException(status_code=403, detail="密码错误，无法提取信息")

    return JSONResponse({"success": True, "secret_message": payload.get("message", "")})
