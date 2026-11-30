# 소스 경로: rag-basics/labs/ch02/lab_common.py
"""2편에서 공통으로 쓰는 데이터 경로와 Docling 설정을 관리합니다."""

import json
import os
from hashlib import file_digest
from pathlib import Path
from tempfile import NamedTemporaryFile
from typing import Literal, NotRequired, TypedDict

from docling.datamodel.accelerator_options import AcceleratorOptions
from docling.datamodel.base_models import ConversionStatus, InputFormat
from docling.datamodel.pipeline_options import (
    ConvertPipelineOptions,
    EasyOcrOptions,
    # OCR을 적용할 영역을 지정합니다. FULL_PAGE는 페이지 전체를 읽습니다.
    OcrMode,
    PdfPipelineOptions,
    PictureDescriptionApiOptions,
    PictureDescriptionVlmEngineOptions,
    RapidOcrOptions,
    TableFormerMode,
    TableStructureOptions,
)
from docling.datamodel.settings import DEFAULT_PAGE_RANGE
from docling.document_converter import (
    DocumentConverter,
    PdfFormatOption,
    PowerpointFormatOption,
    WordFormatOption,
)
from docling_core.types.doc.document import DoclingDocument
from docling_core.types.doc.items.node import DocItem
from pydantic import AnyUrl

LAB = Path(__file__).resolve().parent
DATASETS = LAB.parents[1] / "datasets"
OUTPUT = Path(DATASETS / "processed").resolve()

FILE_PRIVACY_PDF = DATASETS / "개인정보의_안전성_확보조치_기준.pdf"
FILE_PRIVACY_DOCX = DATASETS / "개인정보의_안전성_확보조치_기준.docx"
FILE_TWO_COLUMN_PDF = DATASETS / "실증시험_공고문_2분할.pdf"
FILE_COMPLEX_PDF = DATASETS / "ISMS-P_인증제도_복합.pdf"
FILE_SLIDES_PPT = DATASETS / "ISMS-P_인증제도_요약.pptx"
FILE_WORKBOOK_XLS = DATASETS / "작업내역.xlsx"
FILE_SCAN_PDF = DATASETS / "ISMS-P_인증제도_복합_OCR.pdf"
FILE_FORMATS = {".pdf", ".docx", ".pptx", ".xlsx", ".html", ".htm"}

type OcrEngine = Literal["off", "rapidocr", "tesseract"]


class Location(TypedDict):
    page: int
    bbox: dict[str, object]


class ImageRecord(TypedDict):
    source: str
    sha256: str
    file: str
    page: int
    locations: NotRequired[list[Location]]
    caption: NotRequired[str]
    description: NotRequired[str]
    model: NotRequired[str]


def make_doc_converter(*, do_picture_description: bool = False) -> DocumentConverter:
    """DOCX의 텍스트, 표 구조, 삽입 그림을 직접 읽는 변환기를 만듭니다.

    `do_picture_description`이 True이면 SmolVLM으로 삽입 그림의 한국어 설명을
    생성해 메타데이터에 기록합니다. 기본값은 False입니다.

    `DOCLING_ARTIFACTS_PATH`로 모델 폴더를 지정할 수 있습니다.
    `DOCLING_DEVICE`와 `DOCLING_NUM_THREADS`의 기본값은 각각 auto와 4입니다.
    스레드 수를 정수로 변환할 수 없으면 ValueError가 발생합니다.
    """
    # 미리 준비한 모델이 있으면 환경 변수에 해당 폴더를 지정합니다.
    model_dir = os.getenv("DOCLING_ARTIFACTS_PATH")

    # 환경변수에서 AI 모델의 추론 장치와 CPU 스레드 수를 읽습니다.
    # CPU,GPU 사용을 외부에서 설정한다.
    accelerator_options = AcceleratorOptions(
        device=os.getenv("DOCLING_DEVICE", "auto"),
        num_threads=int(os.getenv("DOCLING_NUM_THREADS", "4")),
    )

    doc_options = ConvertPipelineOptions(
        accelerator_options=accelerator_options,
        artifacts_path=model_dir,
        do_picture_description=do_picture_description,
    )
    if do_picture_description:
        description_options = PictureDescriptionVlmEngineOptions.from_preset("smolvlm")
        description_options.prompt = (
            "이미지의 내용과 주요 정보를 한국어로 상세하게 설명하세요."
        )
        doc_options.picture_description_options = description_options

    return DocumentConverter(
        allowed_formats=[InputFormat.DOCX],
        format_options={
            InputFormat.DOCX: WordFormatOption(pipeline_options=doc_options)
        },
    )


def _make_api_options() -> PictureDescriptionApiOptions:
    gemini_api_key = os.getenv("GEMINI_API_KEY")
    gemini_model = os.getenv("GEMINI_MODEL")
    if not gemini_api_key:
        raise ValueError("GEMINI_API_KEY 환경변수가 설정되지 않았습니다.")

    options = PictureDescriptionApiOptions(
        # 괄호 안에 문자열 리터럴을 연속으로 작성하면 자동으로 하나의 문자열로 결합합니다.
        url=AnyUrl(
            "https://generativelanguage.googleapis.com/v1beta/openai/chat/completions"
        ),
        headers={
            "Authorization": f"Bearer {gemini_api_key}",
            "Content-Type": "application/json",
        },
        params={
            "model": gemini_model,
            "temperature": 0.1,
        },
        prompt=(
            "당신은 문서 이미지 분석 전문가입니다. "
            "다음 이미지의 내용과 주요 정보를 한국어로 "
            "상세하게 설명하세요.\n"
            "1. 이미지의 유형과 전체 내용을 설명하세요.\n"
            "2. 주요 구성 요소와 상호 관계를 설명하세요.\n"
            "3. 이미지에 포함된 주요 텍스트를 추출하세요.\n"
            "4. 그래프라면 축, 범례, 수치, 추세를 설명하세요.\n"
            "5. 다이어그램이라면 구성과 처리 흐름을 설명하세요.\n"
            "6. 확인할 수 없는 정보는 추측하지 마세요."
        ),
        # API 응답 제한 시간 (초)
        timeout=120,
        # 분석용 이미지 렌더링 배율
        scale=2.0,
        # 이미지 처리 배치 크기
        batch_size=1,
        # 작은 이미지도 설명 생성 대상에 포함
        picture_area_threshold=0.0,
    )
    return options


def make_pdf_converter_with_gemini(
    *,
    ocr: bool = False,
    do_table_structure: bool = True,
    generate_picture_images: bool = False,
    do_picture_description: bool = False,
) -> DocumentConverter:

    # 미리 준비한 모델이 있으면 환경 변수에 해당 폴더를 지정합니다.
    model_dir = os.getenv("DOCLING_ARTIFACTS_PATH")

    # 환경변수에서 AI 모델의 추론 장치와 CPU 스레드 수를 읽습니다.
    # CPU,GPU 사용을 외부에서 설정한다.
    accelerator_options = AcceleratorOptions(
        device=os.getenv("DOCLING_DEVICE", "auto"),
        num_threads=int(os.getenv("DOCLING_NUM_THREADS", "4")),
    )

    # 테이블 설정 - 기본값
    table_structure_options = TableStructureOptions(
        mode=TableFormerMode.ACCURATE,
        do_cell_matching=True,
    )

    # PDF 변환 파이프라인에 가속기 설정을 명시적으로 적용합니다.
    pdf_options = PdfPipelineOptions(
        accelerator_options=accelerator_options,
        table_structure_options=table_structure_options,
    )
    # 페이지에 OCR을 적용할지 설정합니다.
    pdf_options.do_ocr = ocr
    # 사전에 준비한 모델 파일의 폴더를 지정합니다.
    pdf_options.artifacts_path = model_dir
    # 표의 행, 열, 셀 구조를 분석할지 설정합니다.
    pdf_options.do_table_structure = do_table_structure
    # 그림의 이미지 데이터를 변환 결과에 포함할지 설정합니다.
    pdf_options.generate_picture_images = generate_picture_images
    # 모델로 그림 설명을 생성할지 설정합니다.
    pdf_options.do_picture_description = do_picture_description

    if do_picture_description:
        # 외부 API 호출 허용
        pdf_options.enable_remote_services = True
        # Gemini OpenAI 호환 API 설정
        pdf_options.picture_description_options = _make_api_options()
    if ocr:
        pdf_options.ocr_options = RapidOcrOptions(
            # RapidOCR은 한 번에 하나의 인식 언어를 사용합니다.
            lang=["iso:ko"],
            backend="onnxruntime",
            mode=OcrMode.FULL_PAGE,
            # PDF 페이지 전체를 OCR에 입력할 때 약 300 DPI로 렌더링합니다.
            scale=300 / 72,
        )

    # PDF 파이프라인에 적용된 가속기 설정을 확인합니다.
    print(
        f"Docling device={pdf_options.accelerator_options.device}, "
        f"threads={pdf_options.accelerator_options.num_threads}"
    )

    return DocumentConverter(
        allowed_formats=[InputFormat.PDF],
        format_options={InputFormat.PDF: PdfFormatOption(pipeline_options=pdf_options)},
    )


def make_pdf_converter(
    *,
    ocr: bool = False,
    do_table_structure: bool = True,
    generate_picture_images: bool = False,
    do_picture_description: bool = False,
) -> DocumentConverter:
    """OCR, 표 분석, 그림 처리 설정을 적용한 PDF 전용 변환기를 만듭니다.

    - `ocr`가 True이면 RapidOCR로 페이지 전체에 한국어 OCR을 적용합니다.
      기본값은 False입니다.
    - `do_table_structure`가 True이면 TableFormer의 ACCURATE 모드로 표 구조를
      분석하고 셀 내용을 대응시킵니다. 기본값은 True입니다.
    - `generate_picture_images`가 True이면 추출한 그림의 이미지 데이터를
      변환 결과에 포함합니다. 기본값은 False입니다.
    - `do_picture_description`이 True이면 SmolVLM에 한국어 프롬프트로
      그림 설명을 요청하고 결과를 메타데이터에 기록합니다. 기본값은 False입니다.

    `DOCLING_ARTIFACTS_PATH`로 사전에 준비한 모델 폴더를 지정할 수 있습니다.
    `DOCLING_DEVICE`와 `DOCLING_NUM_THREADS`로 추론 장치와 CPU 스레드 수를
    설정하며, 기본값은 각각 auto와 4입니다. 스레드 수를 정수로 변환할 수
    없으면 ValueError가 발생합니다.
    """
    # 미리 준비한 모델이 있으면 환경 변수에 해당 폴더를 지정합니다.
    model_dir = os.getenv("DOCLING_ARTIFACTS_PATH")

    # 환경변수에서 AI 모델의 추론 장치와 CPU 스레드 수를 읽습니다.
    # CPU,GPU 사용을 외부에서 설정한다.
    accelerator_options = AcceleratorOptions(
        device=os.getenv("DOCLING_DEVICE", "auto"),
        num_threads=int(os.getenv("DOCLING_NUM_THREADS", "4")),
    )

    # 테이블 설정 - 기본값
    table_structure_options = TableStructureOptions(
        mode=TableFormerMode.ACCURATE,
        do_cell_matching=True,
    )

    # PDF 변환 파이프라인에 가속기 설정을 명시적으로 적용합니다.
    pdf_options = PdfPipelineOptions(
        accelerator_options=accelerator_options,
        table_structure_options=table_structure_options,
    )
    # 페이지에 OCR을 적용할지 설정합니다.
    pdf_options.do_ocr = ocr
    # 사전에 준비한 모델 파일의 폴더를 지정합니다.
    pdf_options.artifacts_path = model_dir
    # 표의 행, 열, 셀 구조를 분석할지 설정합니다.
    pdf_options.do_table_structure = do_table_structure
    # 그림의 이미지 데이터를 변환 결과에 포함할지 설정합니다.
    pdf_options.generate_picture_images = generate_picture_images
    # 모델로 그림 설명을 생성할지 설정합니다.
    pdf_options.do_picture_description = do_picture_description

    if do_picture_description:
        # 모두 cpu,gpu 모드 가능
        # smolvlm은 짧은 그림 설명에 쓰는 경량 기본 모델입니다(256M).
        # granite_vision은 그림을 상세히 설명하는 IBM 모델입니다(2B).
        # qwen은 범용 이미지 설명에 쓰는 Qwen2.5-VL 모델입니다(3B).
        # pixtral은 상세한 그림 설명에 쓰는 대형 Mistral 모델입니다(12B).
        description_options = PictureDescriptionVlmEngineOptions.from_preset("smolvlm")
        description_options.prompt = (
            "이미지의 내용과 주요 정보를 한국어로 상세하게 설명하세요."
        )
        pdf_options.picture_description_options = description_options

    if ocr:
        # 한글 인쇄 문서에서 먼저 비교할 순서입니다.
        # RapidOcrOptions는 PP-OCR의 한국어 인식 모델을 사용합니다(iso:ko).
        # EasyOcrOptions는 한글과 영어가 섞인 문서의 비교 후보입니다(ko, en).
        # TesseractCliOcrOptions는 Tesseract 명령과 한국어 언어 데이터를 사용합니다(kor).
        # TesseractOcrOptions는 같은 Tesseract 엔진을 파이썬 바인딩으로 호출합니다.
        # NemotronOcrOptions는 Linux·CUDA 환경의 다국어 모델입니다(iso:ko).
        # OcrMacOptions는 macOS의 Vision 프레임워크를 사용합니다.
        # OcrAutoOptions는 설치된 엔진을 자동 선택합니다.
        # KserveV2OcrOptions는 원격 OCR 서버의 모델에 따라 한국어 지원이 달라집니다.
        pdf_options.ocr_options = EasyOcrOptions(
            lang=["ko", "en"],  # 인식 언어를 한국어로 지정합니다.
            # FULL_PAGE는 페이지 전체에 OCR을 적용합니다.
            # LAYOUT_REGIONS는 레이아웃에서 감지된 영역에 OCR을 적용합니다.
            # PDF_AWARE_LAYOUT_REGIONS는 감지된 영역 중 PDF 내장 텍스트만 있는 곳을 건너뜁니다.
            # DEFAULT는 현재 PDF_AWARE_LAYOUT_REGIONS와 동일하게 동작합니다.
            mode=OcrMode.FULL_PAGE,
            # onnxruntime은 범용 ONNX Runtime 추론의 기본값입니다(CPU·CUDA GPU).
            # openvino는 Intel 하드웨어에 최적화된 엔진입니다(현재 RapidOCR은 CPU로 실행).
            # paddle은 PaddlePaddle에서 PaddleOCR 모델을 실행합니다(CPU·CUDA GPU).
            # torch는 PyTorch에서 OCR 모델을 실행합니다(CPU·CUDA GPU).
            # CUDA를 사용하려면 백엔드에 맞는 GPU 빌드와 드라이버가 필요합니다.
            # backend="onnxruntime",
            # PDF의 72 DPI 기준 해상도에 배율을 곱해 OCR 입력을 약 300 DPI로 렌더링합니다.
            scale=300 / 72,
            # RapidOCR에 전처리 옵션을 전달해 기본 설정을 덮어씁니다.
            # rapidocr_params={
            #     # 입력 이미지의 긴 변이 이 값을 넘으면 비율을 유지해 축소합니다.
            #     # 기본값은 2,000px이며, 4,000px이면 긴 변이 3,508px인 입력을 여기서 축소하지 않습니다.
            #     "Global.max_side_len": 4000,
            # },
        )

    # PDF 파이프라인에 적용된 가속기 설정을 확인합니다.
    print(
        f"Docling device={pdf_options.accelerator_options.device}, "
        f"threads={pdf_options.accelerator_options.num_threads}"
    )

    return DocumentConverter(
        allowed_formats=[InputFormat.PDF],
        format_options={InputFormat.PDF: PdfFormatOption(pipeline_options=pdf_options)},
    )


def make_ppt_converter(*, do_picture_description: bool = False) -> DocumentConverter:
    """PPT와 PPTX용 변환기를 반환합니다.

    Docling은 슬라이드의 텍스트, 표, 삽입 그림을 PowerPoint 개체에서 직접 읽습니다.
    `do_picture_description`이 True이면 SmolVLM에 한국어로 그림 설명을 요청합니다.
    기본값은 False입니다.

    `DOCLING_ARTIFACTS_PATH`로 사전에 준비한 모델 폴더를 지정할 수 있습니다.
    `DOCLING_DEVICE`와 `DOCLING_NUM_THREADS`로 모델의 추론 장치와 스레드 수를
    설정하며 기본값은 각각 auto와 4입니다.
    """
    ppt_options = ConvertPipelineOptions(
        accelerator_options=AcceleratorOptions(
            device=os.getenv("DOCLING_DEVICE", "auto"),
            num_threads=int(os.getenv("DOCLING_NUM_THREADS", "4")),
        ),
        artifacts_path=os.getenv("DOCLING_ARTIFACTS_PATH"),
        do_picture_description=do_picture_description,
    )
    if do_picture_description:
        description_options = PictureDescriptionVlmEngineOptions.from_preset("smolvlm")
        description_options.prompt = (
            "이미지의 내용과 주요 정보를 한국어로 상세하게 설명하세요."
        )
        ppt_options.picture_description_options = description_options

    ppt_format_option = PowerpointFormatOption(pipeline_options=ppt_options)

    return DocumentConverter(
        allowed_formats=[InputFormat.PPT, InputFormat.PPTX],
        format_options={
            InputFormat.PPT: ppt_format_option,
            InputFormat.PPTX: ppt_format_option.model_copy(deep=True),
        },
    )


# 준비된 변환기와 원본 파일 경로를 받아, 성공한 결과의 DoclingDocument를 반환합니다.
# page_range로 시작 쪽과 끝 쪽을 지정할 수 있습니다. 생략하면 모든 쪽을 읽습니다.
def parse(
    converter: DocumentConverter,
    source: Path,
    *,
    page_range: tuple[int, int] = DEFAULT_PAGE_RANGE,
) -> DoclingDocument:
    result = converter.convert(
        source,
        page_range=page_range,
        raises_on_error=True,  # 기본값
    )
    # raises_on_error =True에서
    #   Docling이 일부 실패에 대해 ConversionError를 먼저 발생시켜 result.status 검사까지 도달하지 않을 수 있습니다.
    # False로 설정해도 호출 자체에서 발생하는 예외는 전파될 수 있습니다.

    # 일부 페이지만 성공한 결과가 정상 산출물로 저장되지 않도록 합니다.
    if result.status != ConversionStatus.SUCCESS:
        details = "; ".join(error.error_message for error in result.errors)
        raise ValueError(f"{source.name} {result.status.value} {details}")
    return result.document


# 문서 요소가 원본의 어느 페이지와 영역에서 추출됐는지 목록으로 반환합니다.
# 각 항목에는 페이지 번호와 영역을 감싸는 사각형 좌표가 담깁니다.
# 위치 기록이 없으면 빈 목록을 반환합니다.
def locations(item: DocItem) -> list[Location]:
    return [
        {
            "page": prov.page_no,
            "bbox": prov.bbox.model_dump(mode="json"),
        }
        for prov in item.prov
    ]


# 파일 내용을 바이트로 읽어 SHA-256 해시를 16진수 문자열로 반환합니다.
# 일괄 처리에서 파일 이름과 관계없이 내용의 중복과 변경을 확인하는 데 사용합니다.
def sha256(path: Path) -> str:
    with path.open("rb") as file:
        return file_digest(file, "sha256").hexdigest()


# 필요한 상위 폴더를 만든 뒤 문자열을 UTF-8 파일로 저장합니다.
def write_text(path: Path, content: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    # 인덱스를 갱신하는 도중 중단되어도 이전 파일 또는 새 파일 전체를 읽을 수 있습니다.
    with NamedTemporaryFile(
        mode="w", encoding="utf-8", dir=path.parent, delete_on_close=False
    ) as temp:
        temp.write(content)
        temp.close()
        Path(temp.name).replace(path)


# 파이썬 데이터를 JSON 문자열로 변환해 write_text()로 저장합니다.
# 한글은 그대로 기록하고, 들여쓰기로 데이터 구조를 읽기 쉽게 표시합니다.
def write_json(path: Path, data: object) -> None:
    write_text(path, json.dumps(data, ensure_ascii=False, indent=2) + "\n")
