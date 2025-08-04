import fitz  # PyMuPDF
import googletrans
import argparse
import json
import re


def clean_text(text):
    """
    Cleans extracted text by fixing hyphenated words.
    """
    # Correctly merge words hyphenated across newlines.
    text = re.sub(r'([a-zA-Z]+)-\n([a-zA-Z]+)', r'\1\2', text)
    return text

def extract_text_with_column_detection(pdf_path):
    """
    Extracts text from a PDF, removing headers/footers and preserving column layout.
    """
    try:
        doc = fitz.open(pdf_path)
        full_text = ""
        for page_num, page in enumerate(doc):
            page_rect = page.rect
            header_y_boundary = page_rect.height * 0.10  # Top 10%
            footer_y_boundary = page_rect.height * 0.85  # Use bottom 15% for robustness

            # Filter out headers and footers from the blocks
            blocks = page.get_text("blocks")
            content_blocks = [
                b for b in blocks
                if not (b[3] < header_y_boundary or b[1] > footer_y_boundary)
            ]

            # Page center for column detection
            page_width = page.rect.width
            center_x = page_width / 2

            left_column = []
            right_column = []

            has_left = any(b[2] < center_x for b in content_blocks)
            has_right = any(b[0] > center_x for b in content_blocks)

            if has_left and has_right:
                # Two-column layout
                for block in content_blocks:
                    block_center_x = (block[0] + block[2]) / 2
                    if block_center_x < center_x:
                        left_column.append(block)
                    else:
                        right_column.append(block)

                left_column.sort(key=lambda b: b[1])
                right_column.sort(key=lambda b: b[1])

                page_text = ("\\n".join([b[4].strip() for b in left_column]) + "\\n" +
                             "\\n".join([b[4].strip() for b in right_column]))
            else:
                # Single-column layout
                content_blocks.sort(key=lambda b: b[1])
                page_text = "\\n".join([b[4].strip() for b in content_blocks])

            full_text += f"--- Page {page_num + 1} ---\\n{page_text}\\n\\n"
        doc.close()
        return full_text
    except Exception as e:
        return f"Error opening or reading PDF: {e}"


def translate_text(text, dest_lang='fa'):
    """
    Translates text to a specified destination language using Google Translate.

    Args:
        text (str): The text to translate.
        dest_lang (str): The destination language code (e.g., 'fa' for Persian).

    Returns:
        str: The translated text, or an error message.
    """
    if not text.strip():
        return "No text to translate."
    try:
        translator = googletrans.Translator()
        translated = translator.translate(text, dest=dest_lang)
        return translated.text
    except Exception as e:
        return f"An error occurred during translation: {e}"

def save_results_to_json(data, output_path):
    """
    Saves the processed data to a JSON file.
    """
    try:
        with open(output_path, 'w', encoding='utf-8') as f:
            json.dump(data, f, ensure_ascii=False, indent=4)
        print(f"Results successfully saved to {output_path}")
    except Exception as e:
        print(f"Error saving results to JSON: {e}")

def main():
    """
    Main function to process the PDF, controlled by command-line arguments.
    """
    parser = argparse.ArgumentParser(
        description="Extracts and translates text from a PDF file."
    )
    parser.add_argument(
        "pdf_file",
        help="The path to the PDF file to process."
    )
    parser.add_argument(
        "-o", "--output",
        help="The path for the output JSON file. Defaults to a name based on the input file."
    )
    parser.add_argument(
        "-l", "--lang",
        default="fa",
        help="The destination language for translation (e.g., 'es', 'fr'). Defaults to 'fa' (Persian)."
    )
    args = parser.parse_args()

    # Determine output file path
    if args.output:
        output_file = args.output
    else:
        output_file = args.pdf_file.replace('.pdf', '_results.json')

    print(f"Processing {args.pdf_file}...")
    extracted_text = extract_text_with_column_detection(args.pdf_file)
    cleaned_text = clean_text(extracted_text)

    print(f"Translating full text to '{args.lang}'...")
    translated_text = translate_text(cleaned_text, dest_lang=args.lang)

    # Structure the final data
    results_data = {
        "source_file": args.pdf_file,
        "destination_language": args.lang,
        "cleaned_text_english": cleaned_text,
        "translated_text": translated_text,
    }

    # Save the results
    save_results_to_json(results_data, output_file)


if __name__ == "__main__":
    main()
