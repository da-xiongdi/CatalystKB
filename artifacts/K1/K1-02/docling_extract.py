import sys
from pathlib import Path

from docling.datamodel.base_models import ConversionStatus, InputFormat
from docling.datamodel.pipeline_options import AcceleratorDevice, AcceleratorOptions, PdfPipelineOptions
from docling.document_converter import DocumentConverter, PdfFormatOption

options = PdfPipelineOptions(
    do_ocr=False,
    do_table_structure=True,
    enable_remote_services=False,
    allow_external_plugins=False,
    artifacts_path=Path(".catalystkb/k1-02/docling-models").resolve(),
    accelerator_options=AcceleratorOptions(num_threads=4, device=AcceleratorDevice.CPU),
)
converter = DocumentConverter(format_options={InputFormat.PDF: PdfFormatOption(pipeline_options=options)})
result = converter.convert(sys.argv[1])
result.document.save_as_json(Path(sys.argv[2]))
print("conversion_status:", result.status, "errors:", len(result.errors))
if result.status != ConversionStatus.SUCCESS:
    sys.exit(2)
