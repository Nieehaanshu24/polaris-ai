import io
import asyncio
import pdfplumber
import docx as python_docx
import logging

logger = logging.getLogger("polaris.services.extraction")

def _normalize_text(text: str) -> str:
    """Helper to clean text"""
    # Replace non-breaking spaces and normalize newlines
    import re
    text = text.replace('\xa0', ' ')
    text = re.sub(r'\n+', '\n', text)
    return text.strip()

def _extract_csv(raw: bytes) -> str:
    import csv
    try:
        text_io = io.StringIO(raw.decode("utf-8", errors="replace"))
        reader = csv.reader(text_io)
        rows = list(reader)
        if not rows:
            return ""
        result = []
        for row in rows:
            result.append(" | ".join(row))
        return _normalize_text("\n".join(result))
    except Exception as e:
        return f"ERROR:CSV -- {str(e)}"

def _extract_excel(raw: bytes) -> str:
    try:
        import pandas as pd
        xl = pd.ExcelFile(io.BytesIO(raw))
        sheets_content = []
        for sheet in xl.sheet_names:
            df = xl.parse(sheet)
            sheet_str = f"--- Sheet: {sheet} ---\n"
            sheet_str += df.to_string(index=False)
            sheets_content.append(sheet_str)
        return _normalize_text("\n\n".join(sheets_content))
    except Exception as e:
        return f"ERROR:EXCEL -- {str(e)}"

def _extract_odt(raw: bytes) -> str:
    try:
        import zipfile
        import xml.etree.ElementTree as ET
        with zipfile.ZipFile(io.BytesIO(raw)) as z:
            content_xml = z.read("content.xml")
            tree = ET.fromstring(content_xml)
            paragraphs = []
            for elem in tree.iter():
                if elem.tag.endswith('p') or elem.tag.endswith('h'):
                    text = "".join(elem.itertext()).strip()
                    if text:
                        paragraphs.append(text)
            return _normalize_text("\n".join(paragraphs))
    except Exception as e:
        return f"ERROR:ODT -- {str(e)}"

def _extract_rtf(raw: bytes) -> str:
    try:
        import re
        text = raw.decode("utf-8", errors="replace")
        pattern = re.compile(r'\\([a-z]{1,32})(-?\d{1,10})?[ ]?|\\\'([0-9a-f]{2})|\\([^a-z])|([{}])|([^\\{}]+)', re.IGNORECASE)
        destinations = {
            'par', 'sect', 'page', 'line', 'tab', 'emdash', 'endash', 'bullet', 'lquote', 'rquote', 'ldblquote', 'rdblquote'
        }
        output = []
        stack = []
        for match in pattern.finditer(text):
            control_word, param, hex_char, special, brackets, plain_text = match.groups()
            if brackets:
                if brackets == '{':
                    stack.append(None)
                elif brackets == '}':
                    if stack:
                        stack.pop()
            elif control_word:
                if control_word in destinations:
                    if control_word in ['par', 'line']:
                        output.append('\n')
                    elif control_word == 'tab':
                        output.append('\t')
            elif hex_char:
                try:
                    output.append(bytes.fromhex(hex_char).decode('utf-8', errors='replace'))
                except Exception:
                    pass
            elif special:
                if special == '~':
                    output.append(' ')
                elif special == '-':
                    output.append('-')
            elif plain_text:
                output.append(plain_text)
        
        cleaned = "".join(output)
        cleaned = re.sub(r' +', ' ', cleaned)
        return _normalize_text(cleaned)
    except Exception as e:
        return f"ERROR:RTF -- {str(e)}"

def _extract_eml(raw: bytes) -> str:
    try:
        from email import message_from_bytes
        from email.policy import default
        msg = message_from_bytes(raw, policy=default)
        
        parts = []
        parts.append(f"Subject: {msg['subject'] or ''}")
        parts.append(f"From: {msg['from'] or ''}")
        parts.append(f"To: {msg['to'] or ''}")
        parts.append(f"Date: {msg['date'] or ''}")
        parts.append("\n--- Body ---")
        
        body = ""
        body_part = msg.get_body(preferencelist=('plain', 'html'))
        if body_part:
            body = body_part.get_content()
            if body_part.get_content_type() == 'text/html':
                import re
                body = re.sub(r'<[^>]+>', '', body)
        else:
            for part in msg.walk():
                if part.get_content_type() == "text/plain":
                    body = part.get_payload(decode=True).decode("utf-8", errors="replace")
                    break
        parts.append(body)
        return _normalize_text("\n".join(parts))
    except Exception as e:
        return f"ERROR:EML -- {str(e)}"

def _extract_doc_fallback(raw: bytes) -> str:
    try:
        import re
        extracted = []
        ascii_strings = re.findall(rb'[a-zA-Z0-9\s\.,;:!@#\$%\^&\*\(\)\-_\+=\[\]\{\}\<\>\?\'\"\n\r\t]{4,}', raw)
        for s in ascii_strings:
            try:
                decoded = s.decode("ascii", errors="ignore").strip()
                if len(decoded) > 10:
                    extracted.append(decoded)
            except Exception:
                pass
        res_str = "\n".join(extracted)
        res_str = re.sub(r'[\x00-\x08\x0b\x0c\x0e-\x1f]', '', res_str)
        res_str = re.sub(r'\s+', ' ', res_str)
        return _normalize_text(res_str)
    except Exception as e:
        return f"ERROR:DOC -- {str(e)}"

def _extract_text_sync(file_name: str, raw: bytes) -> str:
    name = file_name.lower()

    if name.endswith(".pdf"):
        # Try pdfplumber first (best for text PDFs)
        try:
            parts = []
            with pdfplumber.open(io.BytesIO(raw)) as pdf:
                for page in pdf.pages:
                    t = page.extract_text()
                    if t:
                        parts.append(t)
            result = "\n".join(parts).strip()
            if len(result) > 50:
                return _normalize_text(result)
        except Exception as e:
            logger.debug(f"[Extraction] pdfplumber failed: {e}")
            pass
            
        # Fallback: PyPDF2
        try:
            import PyPDF2
            reader = PyPDF2.PdfReader(io.BytesIO(raw))
            parts = []
            for page in reader.pages:
                t = page.extract_text()
                if t:
                    parts.append(t)
            result = "\n".join(parts).strip()
            if len(result) > 50:
                return _normalize_text(result)
        except Exception as e:
            logger.debug(f"[Extraction] PyPDF2 failed: {e}")
            pass

        # Fallback: OCR (This is synchronous and heavy, MUST be run in a thread)
        try:
            logger.info("  [OCR] Standard PDF extraction failed, attempting OCR...")
            from pdf2image import convert_from_bytes
            import pytesseract
            images = convert_from_bytes(raw)
            ocr_text = []
            for img in images:
                ocr_text.append(pytesseract.image_to_string(img))
            ocr_result = "\n".join(ocr_text).strip()
            if len(ocr_result) > 50:
                logger.info("  [OCR] Success. Extracted text via Tesseract.")
                return _normalize_text(ocr_result)
        except Exception as e:
            logger.warning(f"  [OCR] Failed or Tesseract/poppler missing: {e}")
            pass

        # Final Fallback: Gemini Vision OCR
        import os
        api_key = os.getenv("GEMINI_API_KEY")
        if api_key:
            try:
                logger.info("  [Gemini OCR] Attempting Gemini Vision OCR...")
                from google import genai
                import tempfile
                import time

                client = genai.Client(api_key=api_key)
                
                with tempfile.NamedTemporaryFile(delete=False, suffix=".pdf") as tmp:
                    tmp.write(raw)
                    tmp_path = tmp.name

                try:
                    uploaded_file = client.files.upload(file=tmp_path, config={"display_name": "temp_pdf_ocr"})
                    
                    for _ in range(15):
                        file_info = client.files.get(name=uploaded_file.name)
                        if file_info.state.name == "ACTIVE":
                            break
                        time.sleep(2)
                    
                    response = client.models.generate_content(
                        model='gemini-1.5-flash',
                        contents=[
                            uploaded_file,
                            'Extract all the text from this document accurately. Do not add any introductory or concluding remarks. Just output the extracted text.'
                        ]
                    )
                    client.files.delete(name=uploaded_file.name)
                    
                    if response.text:
                        logger.info("  [Gemini OCR] Success.")
                        return _normalize_text(response.text)
                finally:
                    if os.path.exists(tmp_path):
                        os.remove(tmp_path)
            except Exception as e:
                logger.warning(f"  [Gemini OCR] Failed: {e}")
                pass

        return "ERROR:PDF -- Could not extract text. The PDF may be image-based (scanned) and OCR failed."

    elif name.endswith(".docx"):
        try:
            doc = python_docx.Document(io.BytesIO(raw))
            lines = [p.text for p in doc.paragraphs if p.text.strip()]
            return _normalize_text("\n".join(lines))
        except Exception as e:
            return f"ERROR:DOCX -- {str(e)}"

    elif name.endswith(".doc"):
        return _extract_doc_fallback(raw)

    elif name.endswith(".csv"):
        return _extract_csv(raw)

    elif name.endswith(".xlsx") or name.endswith(".xls"):
        return _extract_excel(raw)

    elif name.endswith(".odt"):
        return _extract_odt(raw)

    elif name.endswith(".rtf"):
        return _extract_rtf(raw)

    elif name.endswith(".eml") or name.endswith(".msg"):
        return _extract_eml(raw)

    elif name.endswith(".md") or name.endswith(".markdown") or name.endswith(".txt"):
        try:
            text = raw.decode("utf-8", errors="replace")
            return _normalize_text(text)
        except Exception as e:
            return f"ERROR:TXT -- {str(e)}"

    else:
        # Generic text-decoder fallback
        try:
            text = raw.decode("utf-8", errors="replace")
            return _normalize_text(text)
        except Exception as e:
            return f"ERROR:TXT -- {str(e)}"

async def extract_text(file_name: str, raw: bytes) -> str:
    """Asynchronously extract text from a file without blocking the event loop."""
    text = await asyncio.to_thread(_extract_text_sync, file_name, raw)
    return text
