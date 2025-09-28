import os
import streamlit as st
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

def load_markdown_text():
    combined = ""
    if os.path.exists("Markdown"):
        for file in os.listdir("Markdown"):
            if file.endswith(".md"):
                with open(os.path.join("Markdown", file), "r", encoding="utf-8") as f:
                    combined += f"\n\n### {file}\n\n" + f.read()
    return combined

import_export_agent = Agent(
    name="Import Export Agent",
    model=OpenAIChat(id="gpt-4o-mini"),
    instructions=dedent("""
    You are an Export-Import Compliance Expert. Using the knowledge provided (UK export law + Moroccan import law),
    produce a detailed compliance report for the given product and route (UK → Morocco).
    """),
    search_knowledge=True,
    tools=[GoogleSearchTools()]
)

local_regulations_agent = Agent(
    name="Local Regulations Agent",
    model=OpenAIChat(id="gpt-4o-mini"),
    instructions=dedent("""
    You are a Local Regulation Checker Agent.
    Given a product and a country, check:
    - Product legality
    - Labeling & packaging rules
    - Certification requirements
    - Licenses needed to sell
    - Distribution rules
    - Taxes and duties
    Provide clear, factual information with references if possible.
    """),
    tools=[GoogleSearchTools()]
)

st.set_page_config(page_title="Import Export Specialist", layout="wide")
st.title("Import Export Specialist Multi-Agent System")
product_input = st.text_input("Enter your details", "Export 500 lithium batteries from UK to Morocco")

if st.button("Submit"):
    st.info(" Loading knowledge and running agents...")

    knowledge_text = load_markdown_text()
    full_prompt = f"Knowledge base:\n{knowledge_text}\n\nAnalyze: {product_input}"

    with st.spinner("Running Import-Export Agent..."):
        agent1 = import_export_agent.run(full_prompt)

    st.subheader(" Import-Export Report")
    st.markdown(agent1.content, unsafe_allow_html=True)

    with st.spinner("Running Local Regulations Agent..."):
        agent2 = local_regulations_agent.run(
            f"Check Moroccan local regulations for: {product_input}"
        )

    st.subheader(" Local Regulation Report")
    st.markdown(agent2.content, unsafe_allow_html=True)

    output_html = agent1.content + "<hr>" + agent2.content
    docx_bytes = html2docx(output_html, title="Import-Export Compliance Report")

    st.success("Report generated successfully!")
    st.download_button(
        label=" Download Report (DOCX)",
        data=docx_bytes.getvalue(),
        file_name="regulation_report.docx",
        mime="application/vnd.openxmlformats-officedocument.wordprocessingml.document",
    )
