import argparse
import requests
import json
import os

from system_prompt import system_prompt

def read_srt(filepath):
    """Reads an SRT file and returns a list of subtitle blocks (number, time, text)."""
    blocks = []
    with open(filepath, encoding="utf-8") as f:
        block = []
        for line in f:
            if line.strip() == "":
                if block:
                    blocks.append(block)
                    block = []
            else:
                block.append(line.rstrip("\n"))
        if block:
            blocks.append(block)
    return blocks

def write_srt(blocks, filepath):
    """Writes a list of subtitle blocks to an SRT file."""
    with open(filepath, "w", encoding="utf-8") as f:
        for block in blocks:
            for line in block:
                f.write(line + "\n")
            f.write("\n")

def get_translated_text(text, lang, url, model, temperature):
    prompt = system_prompt.format(lang=lang)
    messages = [
        {"role": "system", "content": prompt},
        {"role": "user", "content": text}
    ]
    headers = {"Content-Type": "application/json"}
    data = {
        "model": model,
        "messages": messages,
        "temperature": temperature,
        "max_tokens": 512
    }
    response = requests.post(url, headers=headers, data=json.dumps(data))
    response.raise_for_status()
    result = response.json()
    return result["choices"][0]["message"]["content"].strip()

def process_srt_file(input_path, output_path, lang, url, model, temperature):
    blocks = read_srt(input_path)
    new_blocks = []
    for block in blocks:
        # SRT block: [number, time, text, ...]
        if len(block) >= 3:
            number = block[0]
            time = block[1]
            text_lines = block[2:]
            text = " ".join(text_lines)
            try:
                translated = get_translated_text(text, lang, url, model, temperature)
            except Exception as e:
                translated = f"[ERROR: {e}]"
            new_block = [number, time, translated]
            new_blocks.append(new_block)
        else:
            new_blocks.append(block)
    write_srt(new_blocks, output_path)

if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--model", type=str, required=True)
    args = parser.parse_args()

    srt_folder = "srt_transcriptions"
    output_dir = "srt_translations"
    url = "http://localhost:8000/v1/chat/completions"
    model = args.model
    temperature = 0

    os.makedirs(output_dir, exist_ok=True)

    for filename in os.listdir(srt_folder):
        if filename.lower().endswith(".srt"):
            srt_path = os.path.join(srt_folder, filename)
            base = os.path.splitext(os.path.basename(srt_path))[0]
            # English translation
            out_eng = os.path.join(output_dir, f"{base}_eng.srt")
            process_srt_file(srt_path, out_eng, "englannin kielelle", url, model, temperature)