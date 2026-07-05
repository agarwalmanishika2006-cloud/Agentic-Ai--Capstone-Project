"""Streamlit dashboard for the PlantOps Guardian capstone demo."""

from __future__ import annotations

from pathlib import Path
import sys

import pandas as pd
import streamlit as st

ROOT = Path(__file__).resolve().parent
SRC = ROOT / "src"
if str(SRC) not in sys.path:
    sys.path.insert(0, str(SRC))

from plantops_guardian.data_service import PlantDataService  # noqa: E402
from plantops_guardian.models import IncidentRequest  # noqa: E402
from plantops_guardian.workflow import run_incident  # noqa: E402


st.set_page_config(page_title="PlantOps Guardian", page_icon="🛡️", layout="wide")
st.title("PlantOps Guardian")
st.caption("Multi-agent industrial incident diagnosis with evidence, challenge and human approval")

service = PlantDataService(ROOT / "data")
assets = pd.read_csv(ROOT / "data" / "assets.csv")
asset_id = st.sidebar.selectbox("Asset", assets["asset_id"].tolist())
provider = st.sidebar.selectbox("Narrative provider", ["offline", "auto", "openai", "groq"])
approval = st.sidebar.radio("Work-order decision", ["Reject", "Approve"], horizontal=True)
st.sidebar.warning("Approval is a demo decision. PlantOps never sends commands to plant equipment.")

telemetry = service.get_telemetry(asset_id)
st.subheader(f"Live incident view: {asset_id}")
st.line_chart(
    telemetry.set_index("timestamp")[["vibration_mm_s", "bearing_temp_c", "motor_current_a"]],
    height=300,
)

if st.button("Run multi-agent diagnosis", type="primary"):
    with st.spinner("Supervisor is coordinating specialist agents..."):
        request = IncidentRequest(
            asset_id=asset_id,
            data_dir=str(ROOT / "data"),
            output_dir=str(ROOT / "demo_output" / asset_id),
            provider=provider,
            approval_mode="auto_approve" if approval == "Approve" else "auto_reject",
        )
        result, _ = run_incident(request)
    review = result["review"]
    col1, col2, col3, col4 = st.columns(4)
    col1.metric("Risk", review.risk_level)
    col2.metric("Confidence", f"{review.confidence:.0%}")
    col3.metric("Continue operation", "YES" if review.safe_to_continue_operation else "NO")
    col4.metric("Work order", result["work_order"].status)
    st.subheader("Ranked root causes")
    for cause in result["root_causes"]:
        st.progress(cause.probability, text=f"{cause.cause}: {cause.probability:.1%}")
    st.subheader("Agent evidence")
    for key in ("telemetry_result", "maintenance_result", "safety_result", "critic_result"):
        agent = result[key]
        with st.expander(f"{agent.agent} - {agent.status}"):
            st.write(agent.summary)
            for finding in agent.findings:
                st.markdown(f"**[{finding.severity}] {finding.title}**  ")
                st.write(finding.description)
    st.success(f"Report created: {result['report_path']}")
