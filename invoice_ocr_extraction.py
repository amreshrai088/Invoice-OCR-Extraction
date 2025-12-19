import os
import re
import json
import pytesseract
from PIL import Image
from pdf2image import convert_from_path

# -------- CONFIG --------
INPUT_DIR = r"D:\project_inter\sample"
OUTPUT_DIR = r"D:\project_inter\sample\image"

TESSERACT_PATH = r"C:\Program Files\Tesseract-OCR\tesseract.exe"
POPPLER_PATH = r"C:\poppler\Library\bin"

pytesseract.pytesseract.tesseract_cmd = TESSERACT_PATH
os.makedirs(OUTPUT_DIR, exist_ok=True)

# -------- PDF to Image --------
def pdf_to_images(pdf_path):
    images = convert_from_path(pdf_path, dpi=300, poppler_path=POPPLER_PATH)
    image_paths = []
    for i, img in enumerate(images):
        img_path = pdf_path.replace(".pdf", f"_page{i+1}.jpg")
        img.save(img_path)
        image_paths.append(img_path)
    return image_paths

# -------- OCR --------
def run_ocr(image_path):
    image = Image.open(image_path)
    text = pytesseract.image_to_string(image)
    return text

# -------- Extract Invoice Data --------
def extract_fields(text):
    result = {
        "invoice_number": None,
        "invoice_date": None,
        "balance_due": None,
        "line_items": []
    }

    lines = [line.strip() for line in text.split("\n") if line.strip()]
    full_text = " ".join(lines)

    match_invoice = re.search(r"invoice\s*#?\s*(\d+)", full_text, re.IGNORECASE)
    if match_invoice:
        result["invoice_number"] = match_invoice.group(1)

    match_date = re.search(
        r"date[:\s]*([A-Za-z]{3,}\s+\d{1,2},?\s+\d{4}|\d{1,2}[/-]\d{1,2}[/-]\d{2,4})",
        full_text,
        re.IGNORECASE
    )
    if match_date:
        result["invoice_date"] = match_date.group(1)

    match_balance = re.search(
        r"(?:balance\s*due|amount\s*due|total\s*due)[:\s]*\$?([\d,]+\.\d{2})",
        full_text,
        re.IGNORECASE
    )
    if match_balance:
        result["balance_due"] = match_balance.group(1)

    start_items = False
    for line in lines:
        if re.search(r'item|description|qty|quantity|price|amount', line, re.IGNORECASE):
            start_items = True
            continue

        if start_items:
            if re.search(r'total', line, re.IGNORECASE):
                break

            parts = line.rsplit(' ', 3)
            if len(parts) == 4:
                desc, qty, rate, amt = parts
                result["line_items"].append({
                    "description": desc,
                    "quantity": qty,
                    "rate": rate.replace('$', '').replace(',', ''),
                    "amount": amt.replace('$', '').replace(',', '')
                })

    return result

# -------- Main --------
if __name__ == "__main__":
    for file in os.listdir(INPUT_DIR):
        if file.lower().endswith(".pdf"):
            pdf_file = os.path.join(INPUT_DIR, file)
            image_files = pdf_to_images(pdf_file)

            for img in image_files:
                ocr_text = run_ocr(img)
                data = extract_fields(ocr_text)
                print(f"File: {file} | Image: {img}")
                print(json.dumps(data, indent=4))
