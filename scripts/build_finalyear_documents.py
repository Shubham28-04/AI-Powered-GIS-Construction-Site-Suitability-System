from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

from docx import Document
from docx.enum.section import WD_SECTION
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH, WD_BREAK
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Inches, Pt, RGBColor


PROJECT_ROOT = Path(__file__).resolve().parents[1]
DOCS_DIR = PROJECT_ROOT / "docs"
ARCHITECTURE_IMAGE = DOCS_DIR / "system_architecture.png"

TITLE_COLOR = RGBColor(17, 40, 66)
ACCENT_COLOR = RGBColor(26, 126, 170)
MUTED_COLOR = RGBColor(74, 91, 111)


@dataclass
class Topic:
    title: str
    focus: str
    implementation: str
    challenge: str
    value: str


def set_cell_text(cell, text: str, *, bold: bool = False) -> None:
    cell.text = ""
    paragraph = cell.paragraphs[0]
    paragraph.paragraph_format.space_after = Pt(2)
    paragraph.paragraph_format.line_spacing = 1.15
    run = paragraph.add_run(text)
    run.bold = bold
    run.font.name = "Calibri"
    run.font.size = Pt(10.5)


def add_page_number(paragraph) -> None:
    run = paragraph.add_run()
    fld_char_begin = OxmlElement("w:fldChar")
    fld_char_begin.set(qn("w:fldCharType"), "begin")
    instr_text = OxmlElement("w:instrText")
    instr_text.set(qn("xml:space"), "preserve")
    instr_text.text = "PAGE"
    fld_char_end = OxmlElement("w:fldChar")
    fld_char_end.set(qn("w:fldCharType"), "end")
    run._r.append(fld_char_begin)
    run._r.append(instr_text)
    run._r.append(fld_char_end)


def configure_document(doc: Document, *, title: str, subtitle: str) -> None:
    section = doc.sections[0]
    section.top_margin = Inches(1)
    section.bottom_margin = Inches(1)
    section.left_margin = Inches(1)
    section.right_margin = Inches(1)
    section.header_distance = Inches(0.45)
    section.footer_distance = Inches(0.45)

    styles = doc.styles
    normal = styles["Normal"]
    normal.font.name = "Calibri"
    normal.font.size = Pt(11)
    normal.paragraph_format.space_after = Pt(6)
    normal.paragraph_format.line_spacing = 1.1

    for style_name, size, color in [
        ("Title", 26, TITLE_COLOR),
        ("Heading 1", 16, ACCENT_COLOR),
        ("Heading 2", 13, ACCENT_COLOR),
        ("Heading 3", 12, TITLE_COLOR),
    ]:
        style = styles[style_name]
        style.font.name = "Calibri"
        style.font.size = Pt(size)
        style.font.color.rgb = color
        style.paragraph_format.space_before = Pt(12 if style_name != "Title" else 0)
        style.paragraph_format.space_after = Pt(6)

    header = section.header.paragraphs[0]
    header.alignment = WD_ALIGN_PARAGRAPH.LEFT
    header_run = header.add_run(title)
    header_run.font.name = "Calibri"
    header_run.font.size = Pt(9)
    header_run.font.color.rgb = MUTED_COLOR

    footer = section.footer.paragraphs[0]
    footer.alignment = WD_ALIGN_PARAGRAPH.RIGHT
    footer.add_run(subtitle + " | Page ")
    add_page_number(footer)


def add_cover_page(doc: Document, *, title: str, subtitle: str, line_three: str, line_four: str) -> None:
    paragraph = doc.add_paragraph()
    paragraph.alignment = WD_ALIGN_PARAGRAPH.CENTER
    paragraph.paragraph_format.space_before = Pt(110)
    run = paragraph.add_run("FINAL YEAR PROJECT")
    run.font.name = "Calibri"
    run.font.size = Pt(15)
    run.bold = True
    run.font.color.rgb = ACCENT_COLOR

    title_para = doc.add_paragraph(style="Title")
    title_para.alignment = WD_ALIGN_PARAGRAPH.CENTER
    title_para.paragraph_format.space_before = Pt(24)
    title_para.paragraph_format.space_after = Pt(10)
    title_run = title_para.add_run(title)
    title_run.bold = True
    title_run.font.color.rgb = TITLE_COLOR

    subtitle_para = doc.add_paragraph()
    subtitle_para.alignment = WD_ALIGN_PARAGRAPH.CENTER
    subtitle_para.paragraph_format.space_after = Pt(18)
    subtitle_run = subtitle_para.add_run(subtitle)
    subtitle_run.font.name = "Calibri"
    subtitle_run.font.size = Pt(14)
    subtitle_run.font.color.rgb = MUTED_COLOR

    for line in [line_three, line_four]:
        para = doc.add_paragraph()
        para.alignment = WD_ALIGN_PARAGRAPH.CENTER
        para.paragraph_format.space_after = Pt(8)
        run = para.add_run(line)
        run.font.name = "Calibri"
        run.font.size = Pt(12)

    doc.add_page_break()


def add_section_page(doc: Document, title: str, paragraphs: list[str]) -> None:
    doc.add_heading(title, level=1)
    for text in paragraphs:
        doc.add_paragraph(text)


def add_manual_toc(doc: Document, entries: list[str]) -> None:
    doc.add_heading("Table of Contents", level=1)
    for index, entry in enumerate(entries, start=1):
        para = doc.add_paragraph(style="Normal")
        para.paragraph_format.space_after = Pt(2)
        para.add_run(f"{index}. {entry}").bold = False
    doc.add_page_break()


def add_table(doc: Document, title: str, headers: list[str], rows: list[list[str]], widths: list[float]) -> None:
    doc.add_paragraph(title).runs[0].bold = True
    table = doc.add_table(rows=1, cols=len(headers))
    table.alignment = WD_TABLE_ALIGNMENT.CENTER
    table.autofit = False
    header_cells = table.rows[0].cells
    for idx, header in enumerate(headers):
        header_cells[idx].width = Inches(widths[idx])
        set_cell_text(header_cells[idx], header, bold=True)
    for row in rows:
        row_cells = table.add_row().cells
        for idx, value in enumerate(row):
            row_cells[idx].width = Inches(widths[idx])
            set_cell_text(row_cells[idx], value)
    doc.add_paragraph("")


def generated_paragraph(project_name: str, chapter: str, topic: Topic, angle: int) -> str:
    if angle == 0:
        return (
            f"{topic.title} is a major concern in {project_name} because {topic.focus}. "
            f"The report treats this topic as a real engineering decision rather than a classroom-only exercise. "
            f"In a construction-oriented GIS workflow, image evidence alone is not enough, and numerical terrain context alone is also incomplete. "
            f"The central design choice of the project is therefore to bring the two together in one readable pipeline so that a normal user can understand what the system is doing and why a specific recommendation has been produced. "
            f"This chapter view frames the topic within {chapter.lower()} and establishes the reasoning base used throughout the platform."
        )
    if angle == 1:
        return (
            f"In implementation terms, the platform addresses {topic.title.lower()} by ensuring that {topic.implementation}. "
            f"The practical result is that each user interaction produces a traceable output instead of a vague map-only observation. "
            f"The frontend communicates this in plain language, while the backend keeps the request structured enough for reproducible inference and later review. "
            f"This balance between simplicity and technical rigor is important for a final-year project because it demonstrates not only modeling skill but also real product thinking, system integration, and usability awareness."
        )
    if angle == 2:
        return (
            f"The main challenge around {topic.title.lower()} is that {topic.challenge}. "
            f"If the application only presented raw values or technical labels, many users would struggle to trust the result or act on it. "
            f"For that reason, the project adds explanatory notes, cleaner workflow ordering, and assistant guidance so the output becomes easier to interpret during demonstrations, review meetings, and viva discussions. "
            f"From an academic perspective, this is a meaningful enhancement because user comprehension is a form of system quality, especially when the software claims to support risk-aware location selection."
        )
    return (
        f"The broader value of {topic.title.lower()} is that {topic.value}. "
        f"It helps connect the algorithmic part of the project with the GIS decision-making part, which is exactly the interdisciplinary strength of the platform. "
        f"In practice, the final system turns a potentially complex analysis chain into a sequence that starts with an uploaded image, continues through terrain and rainfall fusion, and ends with risk, suitability, confidence, and safe-location guidance. "
        f"That outcome supports academic evaluation, portfolio presentation, and future extension toward real-world datasets or field deployments."
    )


def add_topic_block(doc: Document, project_name: str, chapter_name: str, topic: Topic) -> None:
    doc.add_heading(topic.title, level=2)
    for angle in range(4):
        doc.add_paragraph(generated_paragraph(project_name, chapter_name, topic, angle))


def build_logbook(output_docx: Path) -> None:
    doc = Document()
    configure_document(doc, title="GeoBuild AI Logbook", subtitle="Project Logbook")
    add_cover_page(
        doc,
        title="Logbook for GeoBuild AI: GIS-Driven Soil and Site Suitability Analysis",
        subtitle="Four-page project activity record for final-year submission",
        line_three="Prepared as a concise development log for the final-year project",
        line_four="Focus: image upload, GIS data fusion, AGIRE scoring, and safe building recommendation",
    )

    add_section_page(
        doc,
        "Project Overview",
        [
            "GeoBuild AI was planned as an end-to-end AI and GIS platform that accepts a soil or mountain-facing site image, combines the visual signal with terrain and rainfall values, predicts site risk, computes suitability, estimates confidence, and recommends a safer building location. The main objective of the work logged here was to transform a technically rich but sometimes confusing application into a cleaner final-year project experience that can be understood by a non-technical user while still demonstrating meaningful engineering depth.",
            "The logbook records the core development phases: initial project understanding, model and pipeline verification, frontend redesign, backend stabilization, GIS feature alignment, assistant guidance improvements, and final documentation preparation. The practical emphasis throughout the work was not only to make the code run, but also to ensure that the motive of the project remained visible to the user interface and that the software reflected the intended academic problem statement.",
        ],
    )

    add_table(
        doc,
        "Development timeline summary",
        ["Week / Phase", "Primary activity", "Key outcome"],
        [
            ["1", "Project inspection and codebase study", "Identified useful modules, stale UI patterns, and mismatches with the project objective."],
            ["2", "Model and prediction verification", "Confirmed CNN, fusion, AGIRE, uncertainty, and placement modules were available and callable."],
            ["3", "Frontend simplification", "Redesigned the dashboard into a clearer upload -> analyze -> result flow."],
            ["4", "GIS and assistant refinement", "Improved coordinate search, map behavior, and AI suggestion lines for users."],
            ["5", "Testing and documentation", "Completed build verification, backend smoke tests, and report preparation."],
        ],
        [1.0, 2.5, 3.0],
    )

    add_section_page(
        doc,
        "Weekly Work Record",
        [
            "During the first working phase, the main effort was spent on understanding the existing architecture and separating useful implementation from overextended product-style additions. The useful parts included the FastAPI backend, prediction service, trained ML artifacts, map integration, and modular services for predictions, analytics, layers, and locations. The confusing part was that the user-facing interface had drifted away from the simple academic story of uploading a photo and reviewing a site analysis result. This mismatch became the main refinement target.",
            "The second phase focused on validating the technical foundation. The prediction flow was tested with a real sample image from the available dataset, and the system successfully returned soil type, risk level, suitability score, confidence score, and safe-building recommendation. This step was important because it confirmed that the project already possessed a meaningful AI core. Instead of rebuilding the system from scratch, the better engineering decision was to preserve the useful pipeline and improve usability, stability, and explanation quality around it.",
            "The third phase centered on the frontend. The dashboard was rewritten so the primary screen now explains the workflow in three steps, shows the image upload area clearly, allows the user to fill location values from the browser or the map, and displays the result in a cleaner summary card. Unused or distracting workspace language was reduced, page titles were corrected, and the navigation was simplified so normal users could focus on the main task rather than exploring a broad enterprise-style panel structure.",
            "The fourth phase concentrated on bug fixing and GIS support. The map component was made more stable so map style changes no longer break the interaction flow. A coordinate-query fallback was added to search, which means the user can type a pair such as latitude and longitude directly even when external geocoding is unavailable. The assistant was also updated with suggestion-oriented replies that match the final-year project motive, such as prompting the user to upload a clear image, compare candidate points, and review terrain values before trusting a location suggestion.",
            "The final phase was verification and reporting. The frontend build completed successfully, and a backend smoke test confirmed that authentication, prediction requests, coordinate search, and assistant responses all worked correctly after the changes. The closing effort was spent on producing formal academic documents so the implementation work could be presented clearly as a final-year project deliverable rather than only as a runnable code repository.",
        ],
    )

    add_section_page(
        doc,
        "Learning, Issues, and Final Reflection",
        [
            "One of the strongest lessons from this project is that technical capability alone does not make a system successful. The original implementation had many advanced modules, but the user experience made the application harder to follow than necessary. Reframing the interface around the actual project story showed how much value comes from arranging features in a sequence that a normal person can understand. This is especially important in academic software, where examiners often judge both engineering complexity and communication clarity.",
            "A recurring issue during the work was the difference between prototype data quality and production-style expectations. The checked-in dataset provides real images, but some GIS values are proxy-generated rather than collected from live spatial sources. Rather than hide that fact, it was handled transparently and documented as a limitation. This approach improves the honesty of the project report and creates a realistic path for future work, such as connecting real DEM, rainfall, or cadastral data services.",
            "The final reflection is that the project now better matches its intended identity. It presents a clearer path from image upload to analyzed result, keeps the major AI and GIS contributions visible, and supports a stronger final-year demonstration narrative. The current version is both more understandable for first-time users and more defensible during academic evaluation because the interface, backend logic, and documentation now tell the same story."
        ],
    )

    doc.save(output_docx)


def report_topics() -> list[tuple[str, list[Topic]]]:
    return [
        (
            "Chapter 1: Introduction",
            [
                Topic(
                    "Background and domain context",
                    "construction planning in hilly or mixed-terrain regions depends on understanding visible soil conditions and surrounding spatial factors together",
                    "the platform begins with an uploaded image and extends the analysis with slope, elevation, and rainfall data before returning a practical recommendation",
                    "traditional inspection workflows are fragmented, manual, and difficult to explain consistently during academic demonstrations",
                    "the project becomes a concrete example of how AI and GIS can be combined into one decision-support workflow",
                ),
                Topic(
                    "Problem statement",
                    "many site studies rely on separate tools for imagery, GIS review, and engineering judgment, which creates delays and interpretation gaps",
                    "this project unifies classification, fusion, scoring, uncertainty, and placement in a single request-response pipeline",
                    "a disconnected workflow makes it difficult for normal users to understand why one location is safer than another",
                    "the integrated approach helps the system act as both an analysis engine and a teaching-oriented demonstration platform",
                ),
                Topic(
                    "Objectives and expected contributions",
                    "the final-year project must show originality through adaptive risk scoring, uncertainty awareness, and intelligent building placement suggestion",
                    "the application exposes those contributions through user-facing result cards, map support, and a lightweight assistant",
                    "without careful presentation, the novelty of AGIRE and multi-resolution fusion can remain hidden behind generic dashboards",
                    "the completed project demonstrates model integration, geospatial reasoning, software engineering, and user-centric design in one artifact",
                ),
            ],
        ),
        (
            "Chapter 2: Literature Review and Conceptual Basis",
            [
                Topic(
                    "GIS in construction site evaluation",
                    "spatial decision systems are widely used to assess accessibility, terrain, drainage, and land suitability",
                    "the platform operationalizes those ideas with map review, distance calculation, route visualization, geofencing, and coordinate search",
                    "many existing systems remain expert-centric and do not simplify outputs for novice users or academic demonstrations",
                    "this project bridges that gap by translating GIS operations into a straightforward workflow connected to the uploaded site image",
                ),
                Topic(
                    "Image-based soil and terrain interpretation",
                    "computer vision can extract useful visual patterns from surface images, especially when image classes are well defined and preprocessing is consistent",
                    "the system uses a CNN classifier to convert the uploaded image into a soil-type prediction that later influences suitability and risk",
                    "image-only models struggle when environmental context is ignored or when visually similar classes need structured disambiguation",
                    "combining the image branch with terrain features strengthens the practical value of the prediction stage",
                ),
                Topic(
                    "Risk modeling, confidence, and recommendation systems",
                    "modern decision tools often require not only a score but also a confidence view and a recommendation layer",
                    "AGIRE, the uncertainty module, and the placement component provide these roles within the project pipeline",
                    "users can misread a recommendation if the software does not explain whether it is based on limited or strong evidence",
                    "the uncertainty-aware framing improves both trust and interpretability for academic review and future real deployment",
                ),
            ],
        ),
        (
            "Chapter 3: Requirements, Scope, and User Understanding",
            [
                Topic(
                    "Functional requirements",
                    "the software must support image upload, terrain value entry, prediction, result display, map interaction, saved locations, and assistant guidance",
                    "each requirement is implemented as a modular frontend interaction backed by a REST endpoint or local model inference service",
                    "feature growth can easily hide the main use case if the requirements are not prioritized by user importance",
                    "the final interface now emphasizes the analysis path first and positions advanced GIS functions as optional enrichment",
                ),
                Topic(
                    "Non-functional requirements",
                    "a final-year project also needs clarity, responsiveness, maintainability, validation, and clean modular organization",
                    "the frontend uses reusable components and the backend is separated into services, repositories, schemas, and API layers",
                    "without attention to readability and structure, maintenance becomes difficult and small fixes begin to create regressions",
                    "the modular shape of the current codebase supports both presentation quality and future extension",
                ),
                Topic(
                    "Target users and usability expectations",
                    "the main audience includes faculty reviewers, students, and normal first-time users rather than professional GIS analysts alone",
                    "the latest redesign replaces platform-heavy language with task-focused wording such as upload, analyze, map helper, and latest result",
                    "complex navigation, unexplained metrics, and abstract headings reduce comprehension for these users",
                    "the updated experience shows how software engineering can align advanced features with simpler user understanding",
                ),
            ],
        ),
        (
            "Chapter 4: Overall System Architecture",
            [
                Topic(
                    "High-level architecture",
                    "the project is best understood as a layered workflow involving frontend presentation, API orchestration, model inference, and GIS support",
                    "the FastAPI backend exposes prediction, analytics, location, assistant, and spatial endpoints while the React frontend organizes the user journey",
                    "architecture drift can occur when the interface evolves independently from the model pipeline",
                    "a clearer architecture explanation helps reviewers see how each module contributes to the end-to-end outcome",
                ),
                Topic(
                    "Frontend architecture and interaction design",
                    "the frontend must convert a complex set of capabilities into a guided and understandable user experience",
                    "the dashboard now centers on upload, terrain input, map-assisted coordinates, and a clear result panel instead of empty generic workspace tiles",
                    "if the main task is buried, the presence of advanced features can actually reduce perceived system quality",
                    "this reorganization improves usability while preserving the app's modern stack and responsive layout",
                ),
                Topic(
                    "Backend services and integration flow",
                    "the backend coordinates authentication, validation, prediction storage, GIS operations, and assistant responses",
                    "service classes encapsulate location management, analytics logic, prediction persistence, geocoding, and project storage",
                    "mixing transport logic, database logic, and model calls in one place would make debugging and verification difficult",
                    "the current service-based shape supports easier testing and clearer explanation in the report",
                ),
            ],
        ),
        (
            "Chapter 5: Dataset, Inputs, and Preprocessing",
            [
                Topic(
                    "Image dataset profile",
                    "the project uses real soil-category images as the visual branch of the model pipeline",
                    "the checked dataset includes multiple soil classes such as alluvial, arid, black, laterite, mountain, red, and yellow soils",
                    "class imbalance affects the stability of training and the interpretation of accuracy metrics",
                    "documenting the dataset properly is essential because the quality of the CNN branch depends on it directly",
                ),
                Topic(
                    "GIS feature inputs",
                    "terrain and rainfall values make the prediction more realistic because construction suitability is never a visual-only problem",
                    "the inference API accepts slope, elevation, and rainfall alongside optional coordinates and candidate locations",
                    "in the prototype dataset, some non-image GIS values are proxy-generated rather than collected from live authoritative sources",
                    "stating this clearly strengthens the integrity of the project and motivates future upgrades toward real GIS pipelines",
                ),
                Topic(
                    "Preprocessing and input validation",
                    "stable model behavior requires image normalization, structured numeric input handling, and validation of optional candidate location JSON",
                    "the backend parses uploaded files safely, validates coordinates, and checks candidate arrays before invoking the pipeline",
                    "without validation, malformed input can break inference or silently distort the result",
                    "clean preprocessing is one of the reasons the app can now be demonstrated more confidently",
                ),
            ],
        ),
        (
            "Chapter 6: Machine Learning and Adaptive Risk Modules",
            [
                Topic(
                    "CNN soil classification model",
                    "the visual classifier identifies the likely soil class from the uploaded image and supplies the first major feature for downstream analysis",
                    "the trained CNN artifacts are loaded through the backend and reused for lightweight inference rather than expensive retraining",
                    "low-resource training capacity means the project must prioritize stable inference and artifact reuse",
                    "this design keeps the project practical on student hardware while still demonstrating a real ML component",
                ),
                Topic(
                    "Multi-resolution data fusion",
                    "fusion is required because soil appearance, topography, and rainfall describe different but complementary aspects of site suitability",
                    "the pipeline merges image-derived output with numerical terrain inputs before the later risk and score stages are applied",
                    "a weakly explained fusion step can make the overall system feel like several disconnected models placed side by side",
                    "by integrating the fusion explanation into the dashboard and report, the project makes its intelligence chain more coherent",
                ),
                Topic(
                    "AGIRE, uncertainty, and placement suggestion",
                    "the Adaptive Geo-Intelligent Risk Engine is the part that gives the project its distinctive final-year identity",
                    "AGIRE converts the fused information into a suitability score and works with uncertainty estimation and candidate ranking to form the final recommendation",
                    "if only the final label is shown, users do not appreciate the contribution of adaptive risk reasoning and confidence estimation",
                    "making these modules explicit improves both novelty and interpretability in the final system",
                ),
            ],
        ),
        (
            "Chapter 7: GIS Analytics and Spatial Intelligence Workflow",
            [
                Topic(
                    "Interactive map support",
                    "maps provide the spatial context required to understand where the uploaded site actually sits in relation to surrounding locations",
                    "the app includes basemap switching, saved point display, selected location markers, and browser geolocation support",
                    "map features often look impressive but can confuse users if they are not tied to a clear purpose",
                    "the refined workflow now treats the map as a helper for location selection rather than the main story of the application",
                ),
                Topic(
                    "Spatial measurements and route analysis",
                    "distance and route views help users compare their live position with the selected site or stored points",
                    "the backend exposes REST endpoints for coordinate distance and route visualization that are reused by the dashboard and analytics screens",
                    "if spatial tools are presented without explanation, they feel disconnected from the site recommendation objective",
                    "linking them to the site-selection workflow makes the GIS layer easier to justify in the report and viva",
                ),
                Topic(
                    "Polygon studies, overlays, and geofencing",
                    "advanced spatial analysis is useful when the evaluator wants to inspect a broader area after the primary prediction is complete",
                    "polygon drawing, geofence checks, and overlay review are retained as supporting GIS capabilities in the platform",
                    "exposing advanced tools too early can overwhelm a first-time user who only wants to analyze one site image",
                    "their repositioning as optional advanced review features creates a more balanced product experience",
                ),
            ],
        ),
        (
            "Chapter 8: Full-Stack Implementation Details",
            [
                Topic(
                    "React frontend implementation",
                    "the frontend has to express modern product quality while still staying understandable to a beginner",
                    "React, Vite, and Tailwind-oriented styling patterns support modular components, fast builds, and cleaner page organization",
                    "a premium look without a clear workflow can still fail as a user experience",
                    "the latest implementation shows that simplification and polish can coexist when the information hierarchy is corrected",
                ),
                Topic(
                    "FastAPI backend implementation",
                    "the backend must manage secure requests, validation, prediction orchestration, and data persistence without becoming monolithic",
                    "FastAPI endpoints now route requests through dedicated services for auth, predictions, analytics, locations, and GIS operations",
                    "mixing business logic directly inside endpoints would reduce maintainability and make debugging slower",
                    "the modular structure strengthens the production-readiness of the final-year submission",
                ),
                Topic(
                    "Persistence, state, and saved history",
                    "saved locations and prediction history are important because site analysis is rarely a one-shot interaction",
                    "the backend stores user-linked records that can later be reviewed in the assistant or project pages",
                    "if history is not persisted, the project behaves like a toy demo rather than a reusable decision-support tool",
                    "this persistence layer helps the software feel closer to a real GIS SaaS application while remaining lightweight",
                ),
            ],
        ),
        (
            "Chapter 9: Security, Reliability, and Deployment Planning",
            [
                Topic(
                    "Authentication and protected access",
                    "even academic platforms benefit from secure user separation when they store projects, saved points, and historical predictions",
                    "the system includes signup, login, JWT-based access control, role separation, and profile management",
                    "security is often underexplained in student projects even when the implementation exists",
                    "including it in the architecture makes the system look more complete and professionally engineered",
                ),
                Topic(
                    "Validation, logging, and rate limiting",
                    "reliable platforms need more than models; they also need guardrails around invalid or abusive requests",
                    "the backend uses schema validation, structured error handling, request logging, and rate limiting middleware",
                    "without these controls, debugging becomes harder and the user may experience confusing failures",
                    "these additions contribute to production-readiness and reinforce the engineering maturity of the project",
                ),
                Topic(
                    "Local and free-tier deployment strategy",
                    "a realistic deployment story helps convert the project from code submission into an operational portfolio piece",
                    "the repository includes guidance for frontend hosting, backend deployment, environment variables, and container support",
                    "many academic projects stop at localhost and never explain how the system would be run by others",
                    "the deployment narrative strengthens the project's completeness and future usability",
                ),
            ],
        ),
        (
            "Chapter 10: Testing, Results, and Validation",
            [
                Topic(
                    "Functional verification",
                    "system credibility depends on showing that core routes and prediction actions work consistently after refactoring",
                    "the app was verified through a frontend production build and backend smoke tests covering auth, prediction, coordinate search, and assistant responses",
                    "without repeatable verification, interface improvements can accidentally hide deeper regressions",
                    "the final validation approach demonstrates disciplined engineering beyond visual redesign alone",
                ),
                Topic(
                    "Prediction behavior and sample outputs",
                    "the report must discuss not only that the model runs, but also what a typical result looks like and how it should be interpreted",
                    "sample tests returned a valid black-soil prediction with low risk, high suitability, strong confidence, and a ranked candidate recommendation",
                    "raw model outputs can be misleading if the UI does not explain what each field means",
                    "the new result card structure makes the interpretation much more straightforward for evaluators",
                ),
                Topic(
                    "User experience improvements after refinement",
                    "the updated interface was intentionally aligned with the original project motive instead of generic platform language",
                    "the dashboard now foregrounds the upload form, the terrain inputs, the location helper map, and the result explanation",
                    "before refinement, empty metrics and abstract sections weakened the user's understanding of the actual analysis path",
                    "after refinement, the system communicates purpose more clearly and supports a stronger first impression",
                ),
            ],
        ),
        (
            "Chapter 11: Limitations and Future Work",
            [
                Topic(
                    "Prototype data limitations",
                    "the strongest current limitation is that the image branch is real, while part of the auxiliary GIS data is still synthetic or proxy-generated",
                    "the report treats this honestly and proposes future replacement with real digital elevation, rainfall, and cadastral sources",
                    "hiding dataset limitations would weaken the academic integrity of the project",
                    "transparent limitation reporting makes the future roadmap more credible",
                ),
                Topic(
                    "Model and infrastructure limitations",
                    "resource-aware development choices are necessary because student hardware and free deployment tiers cannot support heavy retraining cycles",
                    "the project therefore emphasizes lightweight inference, reusable artifacts, and modest deployment assumptions",
                    "without careful resource planning, the system might become difficult to reproduce or demonstrate reliably",
                    "this constraint-aware design itself is a valid engineering contribution in low-resource academic contexts",
                ),
                Topic(
                    "Forward-looking enhancements",
                    "the project has a clear path toward richer spatial intelligence if future semesters or teams continue the work",
                    "possible upgrades include live GIS data ingestion, real remote-sensing overlays, richer routing, stronger active-learning loops, and improved placement scoring",
                    "future work often becomes vague when it is not linked to concrete current architecture",
                    "because the platform is modular, each enhancement can be placed into a visible system extension path",
                ),
            ],
        ),
        (
            "Chapter 12: Conclusion",
            [
                Topic(
                    "Technical conclusion",
                    "the completed system now demonstrates a meaningful combination of full-stack development, GIS analytics, and machine learning",
                    "the backend, frontend, and ML pipeline operate together as one platform rather than as disconnected experiments",
                    "many projects claim integration but still behave like separate prototypes stitched together late in development",
                    "this project now presents itself more clearly as a coherent platform with a strong academic narrative",
                ),
                Topic(
                    "Product and demonstration conclusion",
                    "the usability-focused refinement is a major part of the final project quality because it affects how the innovation is perceived",
                    "the simplified dashboard, cleaner navigation, better titles, and helpful assistant suggestions make the platform easier to demo and easier to trust",
                    "if users cannot follow the flow, even good models lose impact during evaluation",
                    "the current experience supports presentation, viva explanation, and practical interaction much more effectively",
                ),
                Topic(
                    "Academic conclusion",
                    "as a final-year project, the platform succeeds when it shows originality, integration depth, and awareness of real-world deployment needs",
                    "the combined use of CNN classification, multi-resolution fusion, AGIRE scoring, uncertainty awareness, GIS mapping, and location suggestion meets that expectation",
                    "academic submissions are often strongest when they explain both what was built and why each component matters",
                    "this report therefore presents the project not as a simple app, but as an integrated GIS AI decision-support system with a clear expansion path",
                ),
            ],
        ),
    ]


def build_report(output_docx: Path) -> None:
    doc = Document()
    project_name = "GeoBuild AI"
    configure_document(doc, title="GeoBuild AI Final Report", subtitle="Final Report")
    add_cover_page(
        doc,
        title="GeoBuild AI: Adaptive Geo-Intelligent Risk Engine for Soil and Site Suitability Analysis",
        subtitle="Comprehensive final-year project report",
        line_three="An end-to-end AI + GIS platform for image-based soil analysis, terrain fusion, risk prediction, confidence estimation, and safe building recommendation",
        line_four="Prepared as a portfolio-level academic project report with implementation, testing, and deployment discussion",
    )

    add_section_page(
        doc,
        "Certificate and Declaration",
        [
            "This report presents the work completed for the final-year project titled 'GeoBuild AI: Adaptive Geo-Intelligent Risk Engine for Soil and Site Suitability Analysis.' The project has been prepared as an original engineering exercise focused on integrating soil-image analysis, GIS-assisted terrain interpretation, adaptive risk scoring, uncertainty-aware inference, and safe building location recommendation into one full-stack platform. The implementation and documentation are intended to represent the design, development, testing, and refinement effort completed for academic evaluation.",
            "The work documented here is positioned as an engineering artifact and research-oriented software system. Useful existing libraries, open geospatial resources, and standard machine-learning frameworks were employed where appropriate, but the project contribution lies in the integration strategy, the AGIRE-centered workflow, the usability-aware frontend refinement, and the end-to-end combination of full-stack, GIS, and AI capabilities into one coherent system.",
        ],
    )
    doc.add_page_break()

    add_section_page(
        doc,
        "Acknowledgement",
        [
            "The development of this project reflects the combined influence of academic guidance, open-source communities, documented geospatial tools, and the broader ecosystem of machine-learning research and engineering practice. The work especially benefited from the availability of open Python, JavaScript, mapping, and model-serving libraries that make it possible for a final-year student project to approach a portfolio-quality level of implementation.",
            "Special acknowledgement is also due to the discipline of iterative refinement. The final version of the application improved not only because modules were added, but because the design was repeatedly aligned with the original project motive: upload an image, combine it with terrain values, interpret risk and suitability, and explain the result clearly. That refinement mindset significantly improved both the user experience and the academic clarity of the project.",
        ],
    )
    doc.add_page_break()

    add_section_page(
        doc,
        "Abstract",
        [
            "GeoBuild AI is a full-stack GIS and artificial intelligence platform developed to support construction-oriented site suitability analysis in a way that is both technically meaningful and understandable to end users. The system begins with an uploaded site or mountain-facing soil image and combines it with slope, elevation, and rainfall values. A convolutional neural network classifies the soil type, a multi-resolution fusion stage integrates visual and numerical evidence, the Adaptive Geo-Intelligent Risk Engine computes site suitability and risk, an uncertainty module estimates confidence, and a placement module recommends a safer building location when candidate points are available.",
            "The project was designed under realistic student-project constraints, including limited model training capacity and a need for lightweight deployment. As a result, the implementation emphasizes reusable trained artifacts, modular backend services, responsive frontend design, map-assisted interaction, and validation-driven API behavior. The backend is implemented with FastAPI, while the frontend follows a modern React-based structure. GIS support includes live location usage, saved points, route distance calculation, coordinate search, polygon review, and optional overlay and geofence analysis.",
            "A major outcome of the final refinement phase was the alignment of the user interface with the real academic motive of the project. Instead of presenting an abstract platform dashboard, the application now communicates a simple workflow: upload image, add terrain values, analyze site, and review a clear result summary. This report documents the architecture, implementation, validation, limitations, and future opportunities of the system, showing how the project can be presented as a credible final-year GIS AI platform rather than a basic demonstration tool.",
        ],
    )
    doc.add_page_break()

    toc_entries = ["Certificate and Declaration", "Acknowledgement", "Abstract"]
    toc_entries.extend(chapter for chapter, _topics in report_topics())
    toc_entries.extend([
        "Appendix A: Technology Stack Summary",
        "Appendix B: API and Endpoint Overview",
        "Appendix C: User Workflow Guide",
        "Appendix D: Commands and Deployment Notes",
        "Appendix E: Extended Future Implementation Roadmap",
        "Appendix F: GIS and AI Glossary",
        "Appendix G: References",
    ])
    add_manual_toc(doc, toc_entries)

    add_table(
        doc,
        "Table 1.1: Core project features",
        ["Feature", "Role in the project", "User-facing value"],
        [
            ["CNN soil classification", "Reads the uploaded image and predicts soil type", "Transforms the photo into structured model evidence"],
            ["Multi-resolution data fusion", "Combines image output with slope, elevation, and rainfall", "Improves realism over image-only reasoning"],
            ["AGIRE", "Generates adaptive suitability and risk response", "Provides the project's main novelty and scoring logic"],
            ["Uncertainty-aware recommendation", "Estimates confidence for each prediction", "Helps users judge how strongly to trust the result"],
            ["AI-based placement suggestion", "Ranks candidate building points", "Offers a practical safe-location recommendation"],
        ],
        [1.75, 2.25, 2.5],
    )

    for chapter_name, topics in report_topics():
        doc.add_page_break()
        doc.add_heading(chapter_name, level=1)
        for topic in topics:
            add_topic_block(doc, project_name, chapter_name, topic)

        if chapter_name == "Chapter 4: Overall System Architecture" and ARCHITECTURE_IMAGE.exists():
            doc.add_paragraph("Figure 4.1: Existing project architecture used as the basis for the upgraded platform.").runs[0].bold = True
            doc.add_picture(str(ARCHITECTURE_IMAGE), width=Inches(6.1))
            doc.add_paragraph(
                "The architecture figure illustrates the handoff between the user-facing frontend, the FastAPI service layer, the machine-learning pipeline, and GIS-related support components. In the refined application, the same core logic is retained but surfaced through a clearer workflow."
            )

        if chapter_name == "Chapter 5: Dataset, Inputs, and Preprocessing":
            add_table(
                doc,
                "Table 5.1: Soil class distribution observed in the project dataset",
                ["Soil class", "Approximate count", "Comment"],
                [
                    ["Alluvial", "52", "Smaller class; useful but limited in representation"],
                    ["Arid", "284", "Large class providing stronger visual coverage"],
                    ["Black", "255", "Well represented and used in sample validation"],
                    ["Laterite", "219", "Moderately strong class balance"],
                    ["Mountain", "201", "Important for slope-facing scenarios"],
                    ["Red", "109", "Mid-level representation"],
                    ["Yellow", "69", "Lower class count and higher imbalance risk"],
                ],
                [1.3, 1.2, 4.0],
            )
            add_table(
                doc,
                "Table 5.2: Risk label distribution used in the prototype workflow",
                ["Risk label", "Approximate count", "Interpretation"],
                [
                    ["Low", "876", "Dominant class in the current heuristic label profile"],
                    ["Medium", "131", "Less represented and therefore harder to model evenly"],
                    ["High", "182", "Important for safety signaling despite smaller volume"],
                ],
                [1.4, 1.4, 3.7],
            )

        if chapter_name == "Chapter 8: Full-Stack Implementation Details":
            add_table(
                doc,
                "Table 8.1: Main implementation folders",
                ["Folder", "Purpose", "Representative contents"],
                [
                    ["frontend/", "React user interface", "Pages, components, contexts, API helpers, map view"],
                    ["backend/", "FastAPI service layer", "Routers, schemas, services, repositories, auth, config"],
                    ["ml_module/", "Model pipeline and artifacts", "CNN, fusion, AGIRE, uncertainty, placement"],
                    ["deployment/", "Deployment support", "Docker, Render, Vercel, compose files"],
                    ["scripts/", "Operational helpers", "Setup, run, optimization, and now document generation"],
                ],
                [1.3, 1.8, 3.4],
            )

        if chapter_name == "Chapter 10: Testing, Results, and Validation":
            add_table(
                doc,
                "Table 10.1: Verification highlights",
                ["Area", "Check performed", "Outcome"],
                [
                    ["Frontend", "Production build with Vite", "Build completed successfully after UI refinement"],
                    ["Prediction API", "Image upload, terrain fields, candidate ranking", "Returned valid soil, risk, suitability, confidence, and safe-point output"],
                    ["Location search", "Coordinate query search", "Direct latitude/longitude fallback supported"],
                    ["Assistant", "Simple explanation prompt", "Returned user-friendly project guidance"],
                    ["Map workflow", "Location selection and basemap refresh", "Improved stability after map component update"],
                ],
                [1.2, 2.5, 2.8],
            )

    doc.add_page_break()
    doc.add_heading("Appendix A: Technology Stack Summary", level=1)
    appendix_a = [
        "The frontend stack centers on React, Vite, component-level state management, a structured API helper layer, and a map view built around browser-friendly geospatial interaction. The current UI emphasizes task clarity, mobile responsiveness, and readable workflow steps rather than decorative complexity alone.",
        "The backend stack uses FastAPI, structured schemas, modular services, repositories, JWT-oriented authentication, request validation, rate limiting, logging, and storage for users, projects, locations, layers, geofences, and predictions. This modular separation was especially useful during the refinement phase because it allowed targeted fixes without rewriting the whole application.",
        "The machine-learning stack includes the CNN classifier, feature-fusion logic, AGIRE scoring logic, uncertainty estimation, and building placement suggestion. The project deliberately reuses trained artifacts to fit low-resource development constraints while still demonstrating real inference behavior.",
    ]
    for paragraph in appendix_a:
        doc.add_paragraph(paragraph)

    doc.add_page_break()
    doc.add_heading("Appendix B: API and Endpoint Overview", level=1)
    add_table(
        doc,
        "Key API groups",
        ["Endpoint group", "Purpose", "Representative routes"],
        [
            ["Authentication", "Secure user access and account lifecycle", "/auth/signup, /auth/login, /auth/me"],
            ["Predictions", "Run AI site analysis and inspect history", "/predictions"],
            ["Locations", "Save, search, and export map points", "/locations, /locations/search, /locations/geojson"],
            ["GIS", "Distance and route support", "/gis/distance, /gis/route"],
            ["Analytics and assistant", "Higher-level explanation and polygon insights", "/analytics/*, /assistant/chat"],
        ],
        [1.4, 2.2, 2.9],
    )
    doc.add_paragraph(
        "This endpoint organization reflects the intention to keep transport concerns separate from business logic. The prediction route is deliberately focused on the main academic story: image upload plus terrain inputs produce a model-backed site analysis output."
    )

    doc.add_page_break()
    doc.add_heading("Appendix C: User Workflow Guide", level=1)
    for step in [
        "Open the dashboard and upload a clear mountain or site photo.",
        "Enter slope, elevation, and rainfall, or fill coordinates from the browser location or the selected map point.",
        "Optionally provide candidate building points so the placement module can compare nearby choices.",
        "Run the analysis and review the soil type, risk, suitability, confidence, and safe building location.",
        "Use the AI Assistant page to ask for simple explanations, risk summaries, or viva-ready lines.",
        "Use Map Review only when deeper area inspection, overlays, or geofence checks are needed.",
    ]:
        doc.add_paragraph(step, style="List Number")
    doc.add_paragraph(
        "This sequence is intentionally simple because it aligns the live application with the project's central promise. The user does not need to understand every GIS subsystem before benefiting from the main result."
    )

    doc.add_page_break()
    doc.add_heading("Appendix D: Commands and Deployment Notes", level=1)
    add_table(
        doc,
        "Common local commands",
        ["Task", "Command", "Purpose"],
        [
            ["Install frontend", "npm.cmd install", "Fetch frontend dependencies"],
            ["Run frontend", "npm.cmd run dev", "Start the Vite development server"],
            ["Run backend", "ml_module\\.venv\\Scripts\\python.exe -m uvicorn backend.app.main:app --reload", "Start the FastAPI API"],
            ["Build frontend", "npm.cmd run build", "Produce a production build for local serving"],
            ["Prediction test", "POST /api/v1/predictions with image + GIS values", "Validate the main AI workflow"],
        ],
        [1.2, 3.1, 2.2],
    )
    doc.add_paragraph(
        "For free-tier deployment, the frontend can be hosted on Vercel or Netlify, while the backend can run on Render, Railway, or Fly.io. Production-grade geospatial deployment would benefit from PostgreSQL plus PostGIS, although the local project currently keeps a lightweight runtime database path for development convenience."
    )

    doc.add_page_break()
    doc.add_heading("Appendix E: Extended Future Implementation Roadmap", level=1)
    roadmap_paragraphs = [
        "A natural continuation of the project is the replacement of proxy terrain inputs with real GIS services. The current interface already accepts slope, elevation, rainfall, coordinates, and candidate points in a form that mirrors future operational data needs. Because of that architectural choice, the platform is well positioned to ingest digital elevation model outputs, watershed indicators, rainfall time-series summaries, or survey-grade field observations without redesigning the user-facing prediction flow. This is a major strength because it means the current prototype is not a dead-end academic artifact; it is a structured stepping stone toward a more evidence-rich spatial decision platform.",
        "Another roadmap direction is richer remote-sensing integration. At present, the model accepts a surface-level photo as the visual input. In future iterations, additional imagery sources such as drone orthomosaics, satellite tiles, or multispectral layers could be introduced as contextual overlays or as model features. The GIS architecture already includes map switching, layer upload, and overlay inspection, which provides a practical base for such extension. A future team could therefore explore how localized field photography and broader remote-sensing context interact in site-selection scoring, giving the project a stronger geospatial research dimension.",
        "The AI placement module can also be deepened. The current implementation compares candidate points using the available fused features and risk signals, which is already useful for demonstration and project review. A more advanced version could include weighted cost functions, flood-risk proximity, slope discontinuity penalties, road-access scores, drainage quality indicators, or geotechnical constraints derived from surveyed parcels. Each addition would increase realism, but the important point is that the present system already has the conceptual and technical slot for such logic. The existing safe-location output card is therefore not merely cosmetic; it is a visible endpoint for future optimization research.",
        "A further expansion area is conversational GIS interaction. The lightweight AI assistant now provides simple explanations and practical prompt suggestions, but its role could become much richer. Future work might allow natural-language site queries, context-sensitive map commentary, explanation of why one candidate outranked another, and comparison summaries between multiple analysis runs. This would make the software more accessible to users who are comfortable describing problems in language but less comfortable reading raw spatial data. In an educational setting, such an assistant could also serve as a self-guided tutor during project demonstrations.",
        "Operationally, a stronger data-management layer would improve long-term scalability. A production deployment could move from the lightweight local database approach used in development to PostgreSQL with PostGIS, scheduled analytics refreshes, object storage for images, and structured artifact versioning for models. These changes would support team use, cloud deployment, and more reliable spatial querying. Importantly, the current project structure already separates frontend, backend, ML module, deployment, and scripts, so such scaling work can be taken on incrementally rather than through a disruptive rewrite.",
        "Finally, evaluation methodology can be expanded into a more formal research contribution. A future version of the report could compare model performance across different image qualities, rainfall scenarios, or candidate-location strategies; it could study user comprehension before and after the dashboard simplification; or it could benchmark the AGIRE pipeline against simpler baseline heuristics. These possibilities show that the present platform is not only a software submission but also a basis for follow-on experimentation in geospatial AI usability, lightweight model deployment, and practical risk-aware site recommendation.",
    ]
    for paragraph in roadmap_paragraphs:
        doc.add_paragraph(paragraph)
    add_table(
        doc,
        "Roadmap summary by stage",
        ["Stage", "Focus area", "Expected impact"],
        [
            ["Short-term", "Real GIS data ingestion and stronger map search", "Improves realism and reduces dependence on proxy values"],
            ["Medium-term", "Expanded candidate ranking and environmental constraints", "Makes building recommendation more defensible"],
            ["Long-term", "Cloud deployment with PostGIS and richer assistant reasoning", "Turns the academic project into a more scalable platform"],
        ],
        [1.2, 2.8, 2.5],
    )

    doc.add_page_break()
    doc.add_heading("Appendix F: GIS and AI Glossary", level=1)
    glossary_entries = [
        ("AGIRE", "Adaptive Geo-Intelligent Risk Engine used to convert fused evidence into suitability and risk-oriented interpretation."),
        ("CNN", "Convolutional neural network used to classify the uploaded soil image into a target soil category."),
        ("Data fusion", "The combination of image-derived evidence with slope, elevation, and rainfall values."),
        ("Geofence", "A monitored spatial zone used to mark safe, restricted, or observed areas on the map."),
        ("GeoJSON", "A structured JSON format used to represent points, lines, polygons, and their properties."),
        ("Suitability score", "A final numerical signal showing how appropriate a site is for the intended construction decision."),
        ("Uncertainty score", "A confidence-oriented output that helps explain how strongly the system trusts its recommendation."),
        ("Candidate location ranking", "The comparison process used to suggest the safest building point among multiple provided options."),
        ("Raster basemap", "A tiled map background such as street, terrain, or satellite imagery used for visual spatial context."),
        ("Prediction history", "Stored analysis runs that allow the user to review previous outputs and compare changing conditions."),
    ]
    add_table(
        doc,
        "Glossary of important terms",
        ["Term", "Meaning in this project"],
        [[term, meaning] for term, meaning in glossary_entries],
        [1.6, 4.9],
    )
    for term, meaning in glossary_entries:
        doc.add_paragraph(
            f"{term}: {meaning} In the context of GeoBuild AI, this term is not treated as isolated theory; it directly contributes to the end-to-end site analysis workflow and helps reviewers map project terminology to implementation behavior."
        )

    doc.add_page_break()
    doc.add_heading("Appendix G: References", level=1)
    references = [
        "Goodchild, M. F. Geographic information systems and science foundations.",
        "Longley, P. A., Goodchild, M. F., Maguire, D. J., and Rhind, D. W. Geographic Information Systems and Science.",
        "LeCun, Y., Bengio, Y., and Hinton, G. Deep learning.",
        "Krizhevsky, A., Sutskever, I., and Hinton, G. E. ImageNet classification with deep convolutional neural networks.",
        "Bishop, C. M. Pattern Recognition and Machine Learning.",
        "Aggarwal, C. C. Neural Networks and Deep Learning.",
        "O'Sullivan, D., and Unwin, D. Geographic Information Analysis.",
        "FastAPI official documentation and best practices.",
        "MapLibre GL JS documentation.",
        "Turf.js geospatial utility documentation.",
        "OpenStreetMap and OpenTopoMap usage guidelines.",
        "General software engineering references for modular full-stack design, validation, logging, and deployment.",
    ]
    for reference in references:
        doc.add_paragraph(reference, style="List Bullet")

    doc.save(output_docx)


def main() -> None:
    DOCS_DIR.mkdir(parents=True, exist_ok=True)
    build_logbook(DOCS_DIR / "geobuild_ai_logbook.docx")
    build_report(DOCS_DIR / "geobuild_ai_final_report.docx")


if __name__ == "__main__":
    main()
