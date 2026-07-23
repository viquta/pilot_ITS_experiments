import asyncio
from pathlib import Path
from zipfile import ZIP_DEFLATED, ZipFile
from xml.sax.saxutils import escape

from agents import Agent, OpenAIProvider, RunConfig, Runner, function_tool

LOCAL_MODEL = "llama3.2:latest"
LOCAL_BASE_URL = "http://localhost:11434/v1"
LOCAL_API_KEY = "ollama"


def _build_docx(path: Path, text: str) -> None:
    """Create a tiny valid .docx file without external packages."""
    text = text.strip()
    if not text:
        raise ValueError("text must not be empty")

    content_types_xml = '''<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types">
  <Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/>
  <Default Extension="xml" ContentType="application/xml"/>
  <Override PartName="/word/document.xml" ContentType="application/vnd.openxmlformats-officedocument.wordprocessingml.document.main+xml"/>
  <Override PartName="/word/styles.xml" ContentType="application/vnd.openxmlformats-officedocument.wordprocessingml.styles+xml"/>
  <Override PartName="/docProps/core.xml" ContentType="application/vnd.openxmlformats-package.core-properties+xml"/>
  <Override PartName="/docProps/app.xml" ContentType="application/vnd.openxmlformats-officedocument.extended-properties+xml"/>
</Types>'''

    rels_xml = '''<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">
  <Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/officeDocument" Target="word/document.xml"/>
  <Relationship Id="rId2" Type="http://schemas.openxmlformats.org/package/2006/relationships/metadata/core-properties" Target="docProps/core.xml"/>
  <Relationship Id="rId3" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/extended-properties" Target="docProps/app.xml"/>
</Relationships>'''

    core_xml = '''<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<cp:coreProperties xmlns:cp="http://schemas.openxmlformats.org/package/2006/metadata/core-properties" xmlns:dc="http://purl.org/dc/elements/1.1/" xmlns:dcterms="http://purl.org/dc/terms/" xmlns:dcmitype="http://purl.org/dc/dcmitype/" xmlns:xsi="http://www.w3.org/2001/XMLSchema-instance">
  <dc:title>hello_from_openai_agents</dc:title>
  <dc:creator>openai-agents</dc:creator>
  <cp:lastModifiedBy>openai-agents</cp:lastModifiedBy>
</cp:coreProperties>'''

    app_xml = '''<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<Properties xmlns="http://schemas.openxmlformats.org/officeDocument/2006/extended-properties" xmlns:vt="http://schemas.openxmlformats.org/officeDocument/2006/docPropsVTypes">
  <Application>Microsoft Office Word</Application>
</Properties>'''

    document_xml = f'''<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<w:document xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main">
  <w:body>
    <w:p>
      <w:r>
        <w:t xml:space="preserve">{escape(text)}</w:t>
      </w:r>
    </w:p>
    <w:sectPr>
      <w:pgSz w:w="12240" w:h="15840"/>
      <w:pgMar w:top="1440" w:right="1440" w:bottom="1440" w:left="1440" w:header="720" w:footer="720" w:gutter="0"/>
    </w:sectPr>
  </w:body>
</w:document>'''

    styles_xml = '''<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<w:styles xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main">
  <w:style w:type="paragraph" w:default="1" w:styleId="Normal">
    <w:name w:val="Normal"/>
  </w:style>
</w:styles>'''

    with ZipFile(path, "w", compression=ZIP_DEFLATED) as zf:
        zf.writestr("[Content_Types].xml", content_types_xml)
        zf.writestr("_rels/.rels", rels_xml)
        zf.writestr("docProps/core.xml", core_xml)
        zf.writestr("docProps/app.xml", app_xml)
        zf.writestr("word/document.xml", document_xml)
        zf.writestr("word/styles.xml", styles_xml)


@function_tool
def write_word_file(file_name: str, text: str) -> str:
    """Create a new Microsoft Word .docx file in the current directory.

    Args:
        file_name: The output file name, for example hello_from_openai_agents.docx.
        text: The text to write inside the document.
    """
    target = Path.cwd() / file_name
    _build_docx(target, text)
    return f"Saved Word file to {target}"


async def main() -> None:
    provider = OpenAIProvider(api_key=LOCAL_API_KEY, base_url=LOCAL_BASE_URL)
    agent = Agent(
        name="hello_local_agent",
        instructions=(
            "You are a local file-writing assistant. "
            "When asked to create a Word file, call the write_word_file tool immediately "
            "with the requested file name and exact text."
        ),
        tools=[write_word_file],
        model=LOCAL_MODEL,
        tool_use_behavior="stop_on_first_tool",
    )

    run_config = RunConfig(model_provider=provider)
    result = await Runner.run(
        agent,
        "Create a new Word file in the current directory named hello_from_openai_agents.docx with the text 'hello from openai agents'.",
        run_config=run_config,
    )

    print(result.final_output)


if __name__ == "__main__":
    asyncio.run(main())
