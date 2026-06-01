# -*- coding: utf-8 -*-
"""Build CEN322 report: template structure, styled cover, [n] citations, linked references."""
from pathlib import Path
from docx import Document
from docx.shared import Pt, Inches, RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH, WD_TAB_ALIGNMENT, WD_TAB_LEADER
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.oxml.ns import qn
from docx.oxml import OxmlElement
from docx.opc.constants import RELATIONSHIP_TYPE as RT

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "ForestGuard_CEN322_Report.docx"
CIRCUIT_IMG = ROOT / "docs" / "circuit_design.png"
LOGO_IMG = ROOT / "docs" / "rteu_logo.jpg"

BLACK = RGBColor(0x00, 0x00, 0x00)
LINK_BLUE = "0563C1"
FONT = "Segoe UI"
BODY_SIZE = 12
HEADING_SIZE = 15

# (citation text, url or None)
REFERENCES = [
    ('Espressif Systems, "ESP-IDF Programming Guide, v5.x."', "https://docs.espressif.com/projects/esp-idf/"),
    ('Espressif Systems, "ESP32 I2S Audio Driver."', "https://github.com/espressif/esp-idf/tree/master/components/driver/i2s"),
    ('Ollama Inc., "Ollama: Run large language models locally."', "https://ollama.com"),
    ('Meta AI, "LLaMA 3: Open Foundation and Fine-Tuned Chat Models."', "https://ai.meta.com/llama/"),
    ('Pallets, "Flask: Web development, one drop at a time."', "https://flask.palletsprojects.com/"),
    ('Google, "SpeechRecognition library for Python."', "https://pypi.org/project/SpeechRecognition/"),
    ('Amazon Web Services, "FreeRTOS: Market leading real-time operating system."', "https://www.freertos.org/"),
    ('Aosong Electronics, "DHT11: Digital Temperature and Humidity Sensor." Datasheet.', None),
    ('InvenSense, "INMP441: Omnidirectional Microphone with I2S Digital Output." Datasheet.', None),
    (
        'Maxim Integrated, "MAX98357A: PCM Class D Audio Power Amplifier." Datasheet, 2018.',
        "https://cdn-shop.adafruit.com/product-files/3006/MAX98357A-MAX98357B.pdf",
    ),
    (
        'S. Kumar et al., "IoT-Based Forest Fire Detection and Monitoring System," '
        "IEEE Access, vol. 9, 2021.",
        "https://doi.org/10.1109/ACCESS.2021.3059968",
    ),
    ('Wokwi, "ESP32 Online Circuit Simulator."', "https://wokwi.com"),
]


def add_hyperlink(paragraph, url, text):
    part = paragraph.part
    r_id = part.relate_to(url, RT.HYPERLINK, is_external=True)
    hyperlink = OxmlElement("w:hyperlink")
    hyperlink.set(qn("r:id"), r_id)
    new_run = OxmlElement("w:r")
    r_pr = OxmlElement("w:rPr")
    color = OxmlElement("w:color")
    color.set(qn("w:val"), LINK_BLUE)
    u = OxmlElement("w:u")
    u.set(qn("w:val"), "single")
    r_pr.append(color)
    r_pr.append(u)
    new_run.append(r_pr)
    t = OxmlElement("w:t")
    t.text = text
    new_run.append(t)
    hyperlink.append(new_run)
    paragraph._p.append(hyperlink)


def run(p, text, bold=False, italic=False, size=BODY_SIZE, color=None, font=FONT):
    r = p.add_run(text)
    r.bold = bold
    r.italic = italic
    r.font.size = Pt(size)
    r.font.name = font
    r._element.rPr.rFonts.set(qn("w:eastAsia"), font)
    if color:
        r.font.color.rgb = color
    return r


def center_para(doc, align=WD_ALIGN_PARAGRAPH.CENTER):
    p = doc.add_paragraph()
    p.alignment = align
    return p


def cite_para(doc, parts, size=BODY_SIZE):
    """parts: list of (text, cite) e.g. ('Uses ESP-IDF ', '[1]')"""
    p = doc.add_paragraph()
    for text, cite in parts:
        if text:
            run(p, text, size=size)
        if cite:
            r = run(p, cite, size=size)
            r.font.superscript = False
    for r in p.runs:
        r.font.name = FONT
    return p


def add_horizontal_line(doc):
    p = center_para(doc)
    p_pr = p._element.get_or_add_pPr()
    p_bdr = OxmlElement("w:pBdr")
    bottom = OxmlElement("w:bottom")
    bottom.set(qn("w:val"), "single")
    bottom.set(qn("w:sz"), "18")
    bottom.set(qn("w:space"), "1")
    bottom.set(qn("w:color"), "000000")
    p_bdr.append(bottom)
    p_pr.append(p_bdr)


def section_title(doc, text):
    """Template-style section number (e.g. '1. Introduction') — Segoe UI 15 pt bold."""
    p = doc.add_paragraph()
    run(p, text, bold=True, size=HEADING_SIZE, color=BLACK)
    p.paragraph_format.space_before = Pt(10)
    p.paragraph_format.space_after = Pt(4)


def subsection_title(doc, text):
    p = doc.add_paragraph()
    run(p, text, bold=True, size=HEADING_SIZE, color=BLACK)
    p.paragraph_format.space_before = Pt(6)
    p.paragraph_format.space_after = Pt(2)


def part_banner(doc, text):
    p = doc.add_paragraph()
    run(p, text, bold=True, size=HEADING_SIZE, color=BLACK)
    p.paragraph_format.space_before = Pt(12)
    p.paragraph_format.space_after = Pt(6)


def add_toc_line(doc, title, page_num, bold=False, indent_level=0):
    """One TOC row: title .... page (dot leader, right-aligned page number)."""
    p = doc.add_paragraph()
    p.paragraph_format.space_after = Pt(2)
    if indent_level:
        p.paragraph_format.left_indent = Inches(0.35 * indent_level)
    p.paragraph_format.tab_stops.add_tab_stop(
        Inches(6.15), WD_TAB_ALIGNMENT.RIGHT, WD_TAB_LEADER.DOTS
    )
    run(p, title, bold=bold, size=BODY_SIZE, color=BLACK)
    run(p, "\t", size=BODY_SIZE)
    run(p, str(page_num), size=BODY_SIZE, color=BLACK)


def build_styled_table_of_contents(doc):
    """
    Table of Contents with dot leaders (template style).
    Page numbers are estimates — in Word: right-click TOC → Update Field.
    """
    p = doc.add_paragraph()
    run(p, "Table of Contents", bold=True, size=HEADING_SIZE, color=BLACK)
    p.paragraph_format.space_after = Pt(8)

    # Assignment TOC list (8 items) — dot leaders + page numbers
    entries = [
        ("1. Introduction", 2),
        ("2. Project Description and Objectives", 3),
        ("3. Methods and Materials Used", 7),
        ("4. Arduino Codes and Explanations", 9),
        ("5. Results and Discussion", 12),
        ("6. Conclusion", 14),
        ("7. Appendices (if any)", 15),
        ("8. References", 16),
    ]
    for title, page in entries:
        add_toc_line(doc, title, page)

    doc.add_paragraph()


def build_cover_page_block(doc):
    """Cover Page under Project Assignment Format — logo + filled bullet fields."""
    p = doc.add_paragraph()
    run(p, "Cover Page", bold=True, size=HEADING_SIZE, color=BLACK)

    if LOGO_IMG.exists():
        plogo = center_para(doc)
        plogo.add_run().add_picture(str(LOGO_IMG), width=Inches(1.65))
        doc.add_paragraph()

    p = center_para(doc)
    run(p, "Recep Tayyip Erdoğan University", size=BODY_SIZE, color=BLACK)
    p = center_para(doc)
    run(p, "Engineering and Architecture Faculty", size=BODY_SIZE)
    p = center_para(doc)
    run(p, "Computer Engineering Department", size=BODY_SIZE)
    doc.add_paragraph()

    bullets(
        doc,
        [
            "Project Title: Forest Guard — AI-Powered Voice Assistant for Forest Fire Early Detection on ESP32-S3",
            "Student's Name and Surname: Muhammet İhsan AYAN, Emre KORKMAZ",
            "Student Number: 221401034, 221401006",
            "Date: 03/04/2026",
        ],
    )
    doc.add_paragraph()
    p = center_para(doc)
    run(p, "Instructor: Assoc. Prof. Yıldıran Yılmaz", size=BODY_SIZE)
    doc.add_paragraph()


def build_template_page1(doc):
    """
    Page 1: header, tables (unchanged), Project Assignment Format, logolu Cover Page,
    TOC, PART 1 banner. Content (1. Introduction) starts on next page.
    """
    p = center_para(doc)
    run(p, "RTEU COMPUTER ENGINEERING DEPARTMENT", bold=True, size=HEADING_SIZE, color=BLACK)
    p = center_para(doc)
    run(p, "CEN322-Internet of Things Final Report", bold=True, size=HEADING_SIZE, color=BLACK)

    p = doc.add_paragraph()
    run(p, "This report contains ", size=BODY_SIZE)
    run(p, "2 parts", bold=True, size=BODY_SIZE)
    run(p, ". Each part is worth ", size=BODY_SIZE)
    run(p, "50 points", bold=True, size=BODY_SIZE)
    run(p, ", totaling 100 points. Good luck.", size=BODY_SIZE)

    doc.add_paragraph()
    add_table(
        doc,
        ["Question No", "Part1", "Part2", "TOTAL"],
        [["Points", "50", "50", "100"]],
        col_widths=[1.4, 1.0, 1.0, 1.0],
        center_table=True,
        center_all=True,
    )
    doc.add_paragraph()
    p = doc.add_paragraph()
    run(p, "OVERALL EVALUATION", bold=True, size=HEADING_SIZE, color=BLACK)
    add_table(
        doc,
        ["Part No", "Topics", "LO", "Max Points", "Earned Points"],
        [
            ["1", "IoT System Architecture and Hardware—Software Components", "LO.1, LO.2", "50", ""],
            ["2", "ESP32-S3 Based System Design and Wireless Sensor Integration", "LO.1, LO.2", "50", ""],
            [("TOTAL", True), "", "", ("100", True), ""],
        ],
        col_widths=[0.65, 2.85, 0.75, 0.85, 0.85],
    )

    doc.add_paragraph()
    p = doc.add_paragraph()
    run(p, "Project Assignment Format", bold=True, size=HEADING_SIZE, color=BLACK)

    build_cover_page_block(doc)

    build_styled_table_of_contents(doc)

    doc.add_paragraph()
    p = doc.add_paragraph()
    run(p, "◆ PART 1 – SYSTEM EXPLANATION (LO1 – 50%)", bold=True, size=HEADING_SIZE, color=BLACK)
    doc.add_page_break()  # content starts on next page: 1. Introduction


def heading(doc, text, level=1):
    h = doc.add_heading(text, level=level)
    for r in h.runs:
        r.font.name = FONT
        r.font.size = Pt(HEADING_SIZE)
        r.font.color.rgb = BLACK
        r._element.rPr.rFonts.set(qn("w:eastAsia"), FONT)
    return h


def para(doc, text, bold=False, italic=False):
    p = doc.add_paragraph()
    run(p, text, bold=bold, italic=italic)
    return p


def prompt_cite(doc, question, parts):
    p = doc.add_paragraph()
    run(p, question, bold=True, size=BODY_SIZE, color=BLACK)
    cite_para(doc, parts)


def bullets(doc, items):
    for item in items:
        p = doc.add_paragraph(item, style="List Bullet")
        for r in p.runs:
            r.font.name = FONT
            r.font.size = Pt(BODY_SIZE)


def numbered(doc, items):
    for item in items:
        p = doc.add_paragraph(item, style="List Number")
        for r in p.runs:
            r.font.name = FONT
            r.font.size = Pt(BODY_SIZE)


def code_block(doc, text):
    p = doc.add_paragraph()
    p.paragraph_format.left_indent = Inches(0.3)
    r = p.add_run(text)
    r.font.name = "Consolas"
    r.font.size = Pt(10)


def _set_cell_text(cell, text, bold=False, align=WD_ALIGN_PARAGRAPH.LEFT):
    cell.text = ""
    p = cell.paragraphs[0]
    p.alignment = align
    r = p.add_run(str(text))
    r.bold = bold
    r.font.name = FONT
    r.font.size = Pt(BODY_SIZE)


def add_table(doc, headers, rows, col_widths=None, center_table=False, center_all=False, topic_col=1):
    t = doc.add_table(rows=1 + len(rows), cols=len(headers))
    t.style = "Table Grid"
    if center_table:
        t.alignment = WD_TABLE_ALIGNMENT.CENTER
    for i, h in enumerate(headers):
        ha = WD_ALIGN_PARAGRAPH.LEFT if (not center_all and i == topic_col) else WD_ALIGN_PARAGRAPH.CENTER
        if center_all:
            ha = WD_ALIGN_PARAGRAPH.CENTER
        _set_cell_text(t.rows[0].cells[i], h, bold=True, align=ha)
    for ri, row in enumerate(rows):
        for ci, val in enumerate(row):
            if isinstance(val, tuple):
                text, bold = val
            else:
                text, bold = val, False
            if center_all:
                cell_align = WD_ALIGN_PARAGRAPH.CENTER
            elif ci == topic_col:
                cell_align = WD_ALIGN_PARAGRAPH.LEFT
            else:
                cell_align = WD_ALIGN_PARAGRAPH.CENTER
            _set_cell_text(t.rows[ri + 1].cells[ci], text, bold=bold, align=cell_align)
    if col_widths:
        for i, w in enumerate(col_widths):
            for row in t.rows:
                row.cells[i].width = Inches(w)
    return t


def add_references_section(doc):
    p = doc.add_paragraph()
    run(p, "References", bold=True, size=HEADING_SIZE, color=BLACK)
    for i, (text, url) in enumerate(REFERENCES, start=1):
        p = doc.add_paragraph()
        run(p, f"[{i}] ", bold=False, size=BODY_SIZE)
        run(p, text, size=BODY_SIZE)
        if url:
            p2 = doc.add_paragraph()
            p2.paragraph_format.space_before = Pt(0)
            p2.paragraph_format.left_indent = Inches(0.25)
            add_hyperlink(p2, url, url)
        doc.add_paragraph().paragraph_format.space_after = Pt(4)


def build():
    doc = Document()
    style = doc.styles["Normal"]
    style.font.name = FONT
    style.font.size = Pt(BODY_SIZE)
    style._element.rPr.rFonts.set(qn("w:eastAsia"), FONT)

    build_template_page1(doc)

    section_title(doc, "1. Introduction")
    prompt_cite(
        doc,
        "What is the purpose of the project?",
        [
            (
                "To build an IoT forest-monitoring station on ESP32-S3 that detects fire-related conditions "
                "and provides a voice-controlled assistant. Firmware is developed with ESP-IDF ",
                None,
            ),
            (None, "[1]"),
            ("; audio is processed on a local PC using Flask ", None),
            (None, "[5]"),
            (" and Ollama ", None),
            (None, "[3]"),
            (" without commercial cloud AI APIs.", None),
        ],
    )
    prompt_cite(
        doc,
        "What problem does it solve?",
        [
            (
                "Wildfires require early warning. Forest Guard combines DHT11 ",
                None,
            ),
            (None, "[8]"),
            (
                ", MQ-2 smoke sensing, and IR flame detection with hands-free voice interaction. "
                "A local LLM (LLaMA 3 ",
                None,
            ),
            (None, "[4]"),
            (") improves privacy compared to cloud assistants ", None),
            (None, "[3]"),
            (".", None),
        ],
    )
    prompt_cite(
        doc,
        "Why did you choose this project?",
        [
            (
                "Forest fires cause serious damage to nature and communities. We wanted to build something "
                "useful—not only a sensor alarm, but a system that explains conditions in plain language when "
                "someone asks. This topic let us combine ESP32 hardware, real sensors, and a local voice assistant ",
                None,
            ),
            (None, "[1]"),
            (
                " without sending private audio to the cloud. It also fits the IoT course goals: sensing, networking, "
                "and edge-to-server design in one real-world scenario.",
                None,
            ),
        ],
    )

    section_title(doc, "2. Project Description and Objectives")
    prompt_cite(
        doc,
        "What is the system?",
        [
            ("A distributed IoT system: ESP32-S3 reads DHT11 ", None),
            (None, "[8]"),
            (", MQ-2, IR flame sensor; captures audio via INMP441 ", None),
            (None, "[9]"),
            ("; plays TTS through MAX98357A ", None),
            (None, "[10]"),
            (". PCM is sent to a Flask server ", None),
            (None, "[5]"),
            ("; Ollama ", None),
            (None, "[3]"),
            (" returns contextual replies in English.", None),
        ],
    )
    prompt_cite(
        doc,
        "What are its main components?",
        [
            ("Hardware: ESP32-S3, DHT11, MQ-2, IR flame, INMP441, MAX98357A, speaker. ", None),
            ("Software: ESP-IDF ", None),
            (None, "[1]"),
            (", Flask ", None),
            (None, "[5]"),
            (", SpeechRecognition ", None),
            (None, "[6]"),
            (", Ollama/Llama 3 ", None),
            (None, "[3]"),
            (None, "[4]"),
            (", SQLite logging.", None),
        ],
    )
    prompt_cite(
        doc,
        "What are the project goals?",
        [
            (
                "Detect smoke/flame and trigger spoken alarm; hands-free voice (threshold 150); "
                "log data; LAN-only AI per ",
                None,
            ),
            (None, "[3]"),
            (" and ", None),
            (None, "[5]"),
            (".", None),
        ],
    )

    section_title(doc, "3. System Architecture")
    subsection_title(doc, "3.1 Overall IoT Architecture")
    cite_para(
        doc,
        [
            ("Device layer – ESP32-S3, sensors, INMP441 ", None),
            (None, "[9]"),
            (", MAX98357A ", None),
            (None, "[10]"),
            (". Network layer – Wi-Fi HTTP to Flask ", None),
            (None, "[5]"),
            (". Application layer – STT ", None),
            (None, "[6]"),
            (", Ollama ", None),
            (None, "[3]"),
            (", TTS playback.", None),
        ],
    )
    para(doc, "Block diagram:", bold=True)
    code_block(
        doc,
        "[Sensors] -> ESP32-S3 -> HTTP /stt -> [PC] STT [6] -> Ollama [3] -> /tts -> Speaker [10]",
    )

    subsection_title(doc, "3.2 Hardware Explanation")
    bullets(
        doc,
        [
            "ESP32-S3 role – Captures audio, reads sensors, connects to Wi-Fi, runs the listening task [1][7].",
            "Sensors used – DHT11 [8], MQ-2 (ADC), IR flame sensor, INMP441 I2S microphone [9].",
            "Other components – MAX98357A amplifier and speaker [10].",
            "Why these components? – Digital I2S audio, local sensor fusion, and ESP32-S3 RAM for audio buffers.",
        ],
    )

    subsection_title(doc, "3.3 Software Explanation")
    cite_para(
        doc,
        [
            ("ESP-IDF ", None),
            (None, "[1]"),
            (" toolchain; Python Flask ", None),
            (None, "[5]"),
            ("; SpeechRecognition ", None),
            (None, "[6]"),
            ("; Ollama with LLaMA 3 ", None),
            (None, "[4]"),
            (".", None),
        ],
    )

    subsection_title(doc, "3.4 Network and Communication")
    cite_para(
        doc,
        [
            ("HTTP/1.1 on local Wi-Fi: POST /stt and /tts (Flask ", None),
            (None, "[5]"),
            ("). LLM inference is local via Ollama ", None),
            (None, "[3]"),
            (" — no Groq/OpenAI APIs.", None),
        ],
    )

    doc.add_page_break()
    part_banner(doc, "PART 2 – DESIGN & IMPLEMENTATION (LO2 – 50%)")

    section_title(doc, "4. Materials and Tools Used")
    subsection_title(doc, "4.1 Hardware")
    add_table(
        doc,
        ["Component", "Model / Type", "Quantity"],
        [
            ["ESP32-S3", "ESP32-S3-DevKitC-1", "1"],
            ["I2S microphone", "INMP441 [9]", "1"],
            ["I2S amplifier", "MAX98357A [10]", "1"],
            ["Temp / humidity", "DHT11 [8]", "1"],
            ["Smoke sensor", "MQ-2", "1"],
            ["Flame sensor", "IR module", "1"],
            ["Speaker", "3 W, 4 Ω", "1"],
            ["Breadboard + wires", "400 pts", "1"],
        ],
        [2.0, 2.2, 0.8],
    )

    subsection_title(doc, "4.2 Software")
    bullets(
        doc,
        [
            "ESP-IDF [1]",
            "Flask 3.0 [5]",
            "SpeechRecognition [6]",
            "Ollama + LLaMA 3 [3][4]",
            "FreeRTOS (via ESP-IDF) [7]",
        ],
    )

    section_title(doc, "5. Circuit Design")
    cite_para(
        doc,
        [
            ("Circuit built on breadboard; simulation documented in Wokwi ", None),
            (None, "[12]"),
            (". Pin table matches firmware.", None),
        ],
    )
    add_table(
        doc,
        ["ESP32-S3 Pin", "Component Pin", "Description"],
        [
            ["GPIO 16", "INMP441 SCK", "I2S BCK (mic) [9]"],
            ["GPIO 15", "INMP441 WS", "I2S WS (mic)"],
            ["GPIO 17", "INMP441 SD", "I2S data in"],
            ["GPIO 5", "MAX98357 BCLK", "I2S BCK (spk) [10]"],
            ["GPIO 6", "MAX98357 LRC", "I2S WS (spk)"],
            ["GPIO 7", "MAX98357 DIN", "I2S data out"],
            ["GPIO 8", "DHT11 DATA", "Temp / hum [8]"],
            ["GPIO 4", "MQ-2 AOUT", "Smoke ADC"],
            ["GPIO 9", "IR DO", "Flame detect"],
        ],
        [1.1, 1.3, 2.8],
    )
    if CIRCUIT_IMG.exists():
        para(doc, "Figure 1: Breadboard prototype.", bold=True)
        doc.add_picture(str(CIRCUIT_IMG), width=Inches(5.5))
        doc.paragraphs[-1].alignment = WD_ALIGN_PARAGRAPH.CENTER

    section_title(doc, "6. Arduino Codes and Explanation")
    cite_para(
        doc,
        [
            ("Firmware in C (ESP-IDF ", None),
            (None, "[1]"),
            (") — app_main() and FreeRTOS task Dinleme_Gorevi.", None),
        ],
    )

    subsection_title(doc, "6.1 Program Structure")
    numbered(
        doc,
        [
            "app_main(): GPIO, ADC, I2S [2], Wi-Fi, create task.",
            "Dinleme_Gorevi(): 5 s record; emergency or voice path; HTTP to Flask [5].",
            "Server: STT [6], Ollama [3], TTS playback.",
        ],
    )

    subsection_title(doc, "6.2 Code Snippets")
    code_block(doc, "if (g_fire_detected || g_smoke_detected) { sesi_sunucuya_gonder(...); yanit_seslendir(...); }")
    para(doc, "What the code does:", bold=True)
    cite_para(
        doc,
        [
            ("Sends sensor-enriched audio to Flask ", None),
            (None, "[5]"),
            ("; on emergency returns immediate warning; otherwise STT ", None),
            (None, "[6]"),
            (" and Ollama ", None),
            (None, "[3]"),
            (".", None),
        ],
    )

    section_title(doc, "7. Results and Discussion")
    prompt_cite(
        doc,
        "Does the system work?",
        [
            ("Yes — sensors, voice path, and emergency alerts function with ESP-IDF ", None),
            (None, "[1]"),
            (" and Flask ", None),
            (None, "[5]"),
            (".", None),
        ],
    )
    prompt_cite(
        doc,
        "Are there any network issues?",
        [
            ("ESP32 and PC must share Wi-Fi; firewall rules for Flask port 5000 ", None),
            (None, "[5]"),
            (". Wi-Fi power save disabled in firmware.", None),
        ],
    )
    prompt_cite(
        doc,
        "What problems did you face?",
        [
            ("I2S 32-to-16-bit conversion ", None),
            (None, "[2]"),
            ("; TTS sample rate vs 16 kHz playback ", None),
            (None, "[10]"),
            ("; Google STT needs Internet ", None),
            (None, "[6]"),
            (".", None),
        ],
    )

    section_title(doc, "8. Conclusion")
    cite_para(
        doc,
        [
            ("Objectives met: multi-sensor monitoring, LAN voice assistant (Ollama ", None),
            (None, "[3]"),
            (", LLaMA 3 ", None),
            (None, "[4]"),
            ("), emergency speech, SQLite logging. Future: offline Whisper, Wokwi ", None),
            (None, "[12]"),
            (".", None),
        ],
    )

    section_title(doc, "9. Appendices")
    bullets(
        doc,
        [
            "Appendix A: main/main.c, voice_assistant_server.py (repository).",
            "Appendix B: Circuit photo / Wokwi [12].",
            "Appendix C: README.md setup guide.",
        ],
    )

    add_references_section(doc)
    doc.save(OUT)
    print(f"Created: {OUT}")


if __name__ == "__main__":
    build()
