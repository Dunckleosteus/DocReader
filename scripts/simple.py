#!/usr/bin/env python3
"""
POC: PDF -> OCR -> Clean Text -> TTS.
Outputs:
- {filename}_cleaned.txt (cleaned text)
- {filename}.mp3 (audio, properly merged)
"""
from mistralai.client import Mistral
import re
import sys
import os
import httpx
import asyncio
import base64
import subprocess


def extract_text_with_ocr(pdf_path: str, api_key: str) -> str:
    """Extract text from PDF using Mistral OCR."""
    client = Mistral(api_key=api_key)
    with open(pdf_path, "rb") as f:
        upload_response = client.files.upload(
            file={
                "file_name": os.path.basename(pdf_path),
                "content": f,
            },
            purpose="ocr"
        )
    file_id = upload_response.id
    
    response = client.ocr.process(
        model="mistral-ocr-latest",
        document={"type": "file", "file_id": file_id},
        include_image_base64=False,
    )
    text = "\n".join(page.markdown for page in response.pages)
    return text


def remove_citations(text: str) -> str:
    """Remove citations from text using regex."""
    cleaned = re.sub(r'\[.*?\]|\\(.*?\\)', '', text)
    cleaned = re.sub(r'\s+', ' ', cleaned).strip()
    return cleaned


async def text_to_speech(text: str, api_key: str, voice: str) -> bytes:
    """Generate audio from text using Mistral TTS (with proper MP3 merging)."""
    # Voxtral TTS has a 4096 character limit per request
    max_chunk_size = 4000
    chunks = [text[i:i+max_chunk_size] for i in range(0, len(text), max_chunk_size)]
    
    # Save each chunk as a separate MP3
    chunk_files = []
    async with httpx.AsyncClient(timeout=120.0) as client:
        for i, chunk in enumerate(chunks):
            print(f"  Generating audio for chunk {i+1}/{len(chunks)}...")
            response = await client.post(
                "https://api.mistral.ai/v1/audio/speech",
                headers={
                    "Authorization": f"Bearer {api_key}",
                    "Content-Type": "application/json",
                },
                json={
                    "model": "voxtral-mini-tts-latest",
                    "input": chunk,
                    "voice": voice,
                },
            )
            response.raise_for_status()
            data = response.json()
            audio_data = base64.b64decode(data["audio_data"])
            
            # Save chunk to temp file
            chunk_path = f"/tmp/chunk_{i}.mp3"
            with open(chunk_path, "wb") as f:
                f.write(audio_data)
            chunk_files.append(chunk_path)
    
    # Merge chunks with ffmpeg (fixes headers and prevents trailing off)
    print("  Merging chunks with ffmpeg...")
    list_path = "/tmp/filelist.txt"
    with open(list_path, "w") as f:
        for cf in chunk_files:
            f.write(f"file '{cf}'\n")
    
    merged_path = "/tmp/merged.mp3"
    result = subprocess.run(
        ["ffmpeg", "-f", "concat", "-safe", "0", "-i", list_path, "-c", "copy", merged_path],
        capture_output=True,
        text=True
    )
    if result.returncode != 0:
        print(f"  ffmpeg error: {result.stderr}")
        # Fallback: return first chunk only
        with open(chunk_files[0], "rb") as f:
            return f.read()
    
    # Cleanup
    for cf in chunk_files:
        os.remove(cf)
    os.remove(list_path)
    
    with open(merged_path, "rb") as f:
        audio = f.read()
    os.remove(merged_path)
    return audio


def main():
    if len(sys.argv) != 4:
        print("Usage: python simple.py <pdf_path> <api_key> <voice>")
        print("Example: python simple.py test.pdf $API_KEY Sagall")
        print("Available voices: Sagall, Grelutin, jm, Me")
        sys.exit(1)

    pdf_path = sys.argv[1]
    api_key = sys.argv[2]
    voice_name = sys.argv[3]
    
    # Map voice names to IDs (from your Mistral Studio)
    voice_map = {
        "Sagall": "a2b776c5-587e-4de6-a5ba-489699343c68",
        "Grelutin": "e12cda73-787d-4150-9829-82e421576af5",
        "jm": "e39dd959-b2c7-42ef-8139-6caff71f44a5",
        "Me": "64f70c4b-e1ed-4b87-9843-4afa75c8be26",
    }
    voice = voice_map.get(voice_name, voice_name)

    if not os.path.exists(pdf_path):
        print(f"Error: PDF file not found: {pdf_path}")
        sys.exit(1)

    # Step 1: OCR
    print("Step 1: Extracting text from PDF...")
    text = extract_text_with_ocr(pdf_path, api_key)
    print(f"Extracted {len(text)} characters.")

    # Step 2: Clean
    print("Step 2: Removing citations...")
    cleaned_text = remove_citations(text)
    print(f"Cleaned text: {len(cleaned_text)} characters.")

    # Save text
    text_output = os.path.splitext(pdf_path)[0] + "_cleaned.txt"
    with open(text_output, "w", encoding="utf-8") as f:
        f.write(cleaned_text)
    print(f"Text saved to: {text_output}")

    # Step 3: TTS
    print(f"Step 3: Generating audio with voice '{voice_name}'...")
    audio = asyncio.run(text_to_speech(cleaned_text, api_key, voice))

    audio_output = os.path.splitext(pdf_path)[0] + ".mp3"
    with open(audio_output, "wb") as f:
        f.write(audio)
    print(f"Audio saved to: {audio_output}")


if __name__ == "__main__":
    main()
