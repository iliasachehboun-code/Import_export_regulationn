import os
import markdown2
from textwrap import dedent
from mistralai import Mistral
from html2docx import html2docx
from agno.models.openai import OpenAIChat
from agno.agent import Agent
from agno.tools.googlesearch import GoogleSearchTools

os.environ["OPENAI_API_KEY"] = ""
os.environ["MISTRAL_API_KEY"] = ""

mistral_key = os.environ["MISTRAL_API_KEY"]  
client = Mistral(api_key=mistral_key)


def ocr_pdf(pdf_path):
    if not os.path.exists(pdf_path):
        print(f" PDF file not found: {pdf_path}")
        return False

    print(f" Running OCR for {pdf_path} ...")
    uploaded_pdf = client.files.upload(
        file={"file_name": pdf_path, "content": open(pdf_path, "rb")},
        purpose="ocr"
    )

    signed_url = client.files.get_signed_url(file_id=uploaded_pdf.id)

    ocr_response = client.ocr.process(
        model="mistral-ocr-latest",
        document={"type": "document_url", "document_url": signed_url.url},
        include_image_base64=False
    )

    os.makedirs("Markdown", exist_ok=True)
    md_path = os.path.join("Markdown", os.path.basename(pdf_path).replace(".pdf", ".md"))
    with open(md_path, "w", encoding="utf-8") as f:
        f.write("\n".join([page.markdown for page in ocr_response.pages]))

    print(f" OCR completed → {md_path}")
    return True

def load_markdown_text():
    """Combine all Markdown files into one string to inject into prompt."""
    if not os.path.exists("Markdown"):
        return ""
    combined = ""
    for file in os.listdir("Markdown"):
        if file.endswith(".md"):
            with open(os.path.join("Markdown", file), "r", encoding="utf-8") as f:
                combined += f"\n\n### {file}\n\n" + f.read()
    return combined

import_export_agent = Agent(
    name="Import Export Agent",
    model=OpenAIChat(id="gpt-4o-mini"),
    instructions=dedent("""
    You are an Export-Import Compliance Expert. You have access to the UK export law and Moroccan import law (provided in markdown below).
    Using this knowledge, produce a detailed, step-by-step compliance report for the given product and shipment route.
    Include:
    - UK export licences, restrictions, taxes, documents
    - Moroccan import permits, quantity limits, duties, prohibited items
    - How taxes are calculated and compliance penalties
    - A final summary with recommendations
    """),
    search_knowledge=True,
    tools=[GoogleSearchTools()]
)

local_regulations_agent = Agent(
    name="Local Regulations Agent",
    model=OpenAIChat(id="gpt-4o-mini"),
    instructions=dedent("""
    You are a Local Regulation Checker. For the given product and country, report on:
    - Legality of sale
    - Labeling & packaging rules
    - Certification requirements
    - Licenses needed to sell
    - Distribution rules
    - Taxes and duties
    """),
    tools=[GoogleSearchTools()]
)

if __name__ == "__main__":
  
    print(" Loading Markdown knowledge...")
    knowledge_text = load_markdown_text()

    product_details = "Electronic air purifier exported from UK to Morocco"
    full_prompt = f"Knowledge base:\n{knowledge_text}\n\nAnalyze: {product_details}"

    print(" Running Import-Export Agent...")
    agent1 = import_export_agent.run(full_prompt)
    output_html = agent1.content + "<hr>"

    print(" Running Local Regulations Agent...")
    agent2 = local_regulations_agent.run(
        "Check Moroccan local regulations for electronic air purifier after import"
    )
    output_html += agent2.content

    docx_bytes = html2docx(output_html, title="Import-Export Compliance Report")
    with open("regulation_report.docx", "wb") as f:
        f.write(docx_bytes.getvalue())

    print(" Saved report → regulation_report.docx")
