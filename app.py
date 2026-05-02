# -*- coding: utf-8 -*-
"""
app.py  —  Operation Dossier
=============================
A WWII-style classified intelligence dossier generator.
Powered by Groq / Llama-4-Scout. Deployed on Streamlit Cloud.
"""

import json
import os
import random
import re
import string
from datetime import datetime

import requests
import streamlit as st
from groq import Groq

# ---------------------------------------------------------------------------
# Page config — must be first Streamlit call
# ---------------------------------------------------------------------------
st.set_page_config(
    page_title="Operation Dossier",
    page_icon="🗂",
    layout="wide",
    initial_sidebar_state="expanded",
)

# ---------------------------------------------------------------------------
# Constants
# ---------------------------------------------------------------------------
MODEL = "meta-llama/llama-4-scout-17b-16e-instruct"

DOCTRINES = {
    "combined": "Combined Doctrinal Framework (Allison + Brzezinski + Sun Tzu + Rommel)",
    "allison":  "Graham Allison — Essence of Decision: Rational Actor, Organizational Process, and Governmental Politics models",
    "brzezinski": "Zbigniew Brzezinski — The Grand Chessboard: Eurasian pivots, buffer states, geopolitical primacy",
    "sunzu":    "Sun Tzu — The Art of War: deception, terrain mastery, knowing the enemy, winning without fighting",
    "rommel":   "Rommel — La Guerre Sans Haine: speed, initiative, gap exploitation, moral courage, mobile warfare",
}

VOICE_MAP = {
    "general":  "a senior intelligence analyst briefing a four-star general",
    "ceo":      "a strategic advisor briefing a board of directors and CEO",
    "diplomat": "a senior diplomat briefing the Secretary of State",
    "field":    "a field commander briefing special operations units before insertion",
}

ENTITY_TYPES = ["Auto-Detect", "Nation-State", "Corporation", "Armed Group",
                "Organization", "Social Movement", "Individual", "Alliance"]

# ---------------------------------------------------------------------------
# CSS injection — WWII paper aesthetic
# ---------------------------------------------------------------------------
CSS = """
<style>
@import url('https://fonts.googleapis.com/css2?family=Special+Elite&family=Courier+Prime:ital,wght@0,400;0,700;1,400&family=Oswald:wght@400;600;700&display=swap');

/* ── Reset & base ─────────────────────────────── */
html, body, [class*="css"] {
    background-color: #0d0b08 !important;
}
.stApp {
    background: #0d0b08;
    font-family: 'Courier Prime', monospace;
}

/* ── Sidebar ──────────────────────────────────── */
[data-testid="stSidebar"] {
    background: #110f0b !important;
    border-right: 1px solid #2a2010 !important;
}
[data-testid="stSidebar"] * {
    font-family: 'Courier Prime', monospace !important;
}

/* ── Hide Streamlit chrome ────────────────────── */
#MainMenu, footer, header { visibility: hidden; }
[data-testid="stToolbar"] { display: none; }

/* ── Buttons ──────────────────────────────────── */
.stButton > button {
    background: transparent !important;
    border: 2px solid #8b6914 !important;
    color: #c8a84a !important;
    font-family: 'Oswald', sans-serif !important;
    letter-spacing: .25em !important;
    text-transform: uppercase !important;
    font-size: 13px !important;
    padding: 10px 24px !important;
    border-radius: 0 !important;
    width: 100% !important;
    transition: all .2s !important;
}
.stButton > button:hover {
    border-color: #c8a84a !important;
    color: #f0d060 !important;
    background: rgba(200,168,74,.06) !important;
}

/* ── Inputs / Select ──────────────────────────── */
.stTextArea textarea, .stSelectbox select,
[data-testid="stTextArea"] textarea {
    background: #0a0806 !important;
    border: 1px solid #2a2010 !important;
    border-left: 3px solid #8b6914 !important;
    color: #d4b84a !important;
    font-family: 'Courier Prime', monospace !important;
    font-size: 13px !important;
    border-radius: 0 !important;
}
.stTextArea textarea:focus {
    border-color: #c8a84a !important;
    box-shadow: none !important;
}
.stSelectbox > div > div {
    background: #0a0806 !important;
    border: 1px solid #2a2010 !important;
    border-radius: 0 !important;
    color: #a09060 !important;
}

/* ── Labels ───────────────────────────────────── */
.stTextArea label, .stSelectbox label {
    font-family: 'Courier Prime', monospace !important;
    font-size: 10px !important;
    letter-spacing: .2em !important;
    text-transform: uppercase !important;
    color: #5a4a2a !important;
}

/* ── Tabs ─────────────────────────────────────── */
.stTabs [data-baseweb="tab-list"] {
    background: transparent !important;
    gap: 0 !important;
    border-bottom: 2px solid #3a2e1a !important;
}
.stTabs [data-baseweb="tab"] {
    background: #1a1408 !important;
    border: 1px solid #2a2010 !important;
    border-bottom: none !important;
    color: #5a4a2a !important;
    font-family: 'Special Elite', cursive !important;
    font-size: 11px !important;
    letter-spacing: .15em !important;
    text-transform: uppercase !important;
    border-radius: 0 !important;
    margin-right: 3px !important;
    padding: 8px 20px !important;
}
.stTabs [aria-selected="true"] {
    background: #e8dfc8 !important;
    color: #1a1208 !important;
    border-color: #b8a882 !important;
}

/* ── Expander ─────────────────────────────────── */
.streamlit-expanderHeader {
    background: #1a1408 !important;
    border: 1px solid #2a2010 !important;
    border-radius: 0 !important;
    font-family: 'Courier Prime', monospace !important;
    color: #8a7a4a !important;
    font-size: 11px !important;
    letter-spacing: .15em !important;
}
.streamlit-expanderContent {
    background: #14110a !important;
    border: 1px solid #2a2010 !important;
    border-top: none !important;
}

/* ── Divider ──────────────────────────────────── */
hr { border-color: #2a2010 !important; }

/* ── Spinner ──────────────────────────────────── */
.stSpinner > div { border-top-color: #c8a84a !important; }

/* ── Scrollbar ────────────────────────────────── */
::-webkit-scrollbar { width: 5px; height: 5px; }
::-webkit-scrollbar-track { background: #0d0b08; }
::-webkit-scrollbar-thumb { background: #3a3020; }

/* ── Paper classes (used via st.markdown unsafe) ─ */
.paper-wrap {
    background: #e8dfc8;
    color: #1a1208;
    font-family: 'Courier Prime', monospace;
    position: relative;
    box-shadow: 4px 4px 0 rgba(0,0,0,.35), 8px 8px 0 rgba(0,0,0,.18);
    margin-bottom: 0;
}
.paper-holes {
    position: absolute; left: 0; top: 0; bottom: 0;
    width: 34px;
    background: #d4c9aa;
    border-right: 1px dashed #b8a882;
}
.paper-holes-inner { padding-left: 46px; }
.paper-body { padding: 20px 28px 20px 54px; }
.doc-classification {
    font-family: 'Special Elite', cursive;
    font-size: 13px; letter-spacing: .35em;
    color: #8b1a1a;
    border: 2px solid #8b1a1a;
    display: inline-block;
    padding: 2px 14px;
    transform: rotate(-.3deg);
    margin-bottom: 12px;
}
.doc-title {
    font-family: 'Special Elite', cursive;
    font-size: 28px; color: #1a1208;
    line-height: 1.1; margin-bottom: 4px;
}
.doc-sub {
    font-family: 'Courier Prime', monospace;
    font-size: 11px; color: #3d3020;
    letter-spacing: .1em; text-transform: uppercase;
}
.stamp {
    font-family: 'Special Elite', cursive;
    font-size: 11px; letter-spacing: .2em;
    text-transform: uppercase;
    padding: 3px 10px;
    border: 2px solid currentColor;
    display: inline-block;
}
.stamp-red   { color: #8b1a1a; transform: rotate(-1.5deg); }
.stamp-green { color: #1a4a1a; transform: rotate(.8deg);   }
.stamp-blue  { color: #1a2a4a; transform: rotate(-2.5deg); }
.sec-title {
    font-family: 'Special Elite', cursive;
    font-size: 13px; letter-spacing: .25em;
    text-transform: uppercase; color: #1a1208;
    border-bottom: 1px solid #3d3020;
    margin-bottom: 10px; padding-bottom: 2px;
}
.typed {
    font-family: 'Courier Prime', monospace;
    font-size: 12.5px; color: #1a1208;
    line-height: 1.85; white-space: pre-wrap;
}
.field-row {
    display: flex; margin-bottom: 7px; gap: 0;
}
.field-key {
    font-family: 'Courier Prime', monospace;
    font-size: 11px; letter-spacing: .1em;
    color: #3d3020; text-transform: uppercase;
    min-width: 170px; flex-shrink: 0;
    padding-right: 8px;
}
.field-val {
    font-family: 'Courier Prime', monospace;
    font-size: 12px; color: #1a1208;
    flex: 1; border-bottom: 1px dotted #b8a882;
}
.intel-card {
    background: #d4c9aa;
    border: 1px solid #b8a882;
    border-top: 3px solid #1a1208;
    padding: 10px 12px;
    margin-bottom: 10px;
}
.intel-name {
    font-family: 'Special Elite', cursive;
    font-size: 14px; color: #1a1208; margin-bottom: 3px;
}
.intel-role {
    font-size: 9px; letter-spacing: .15em;
    text-transform: uppercase; color: #3d3020; margin-bottom: 6px;
}
.doc-footer {
    border-top: 2px solid #1a1208;
    padding: 10px 28px 16px 54px;
    display: flex; justify-content: space-between; align-items: flex-end;
}
.annotation {
    font-family: 'Special Elite', cursive;
    font-size: 12px; color: #1a3a6a;
    display: inline-block; transform: rotate(-1.5deg);
}
.annotation-red { color: #8b1a1a; }
</style>
"""


# ---------------------------------------------------------------------------
# Groq system prompt
# ---------------------------------------------------------------------------
def build_system_prompt(doctrine_key: str, voice_key: str) -> str:
    doctrine_text = DOCTRINES.get(doctrine_key, DOCTRINES["combined"])
    voice_text = VOICE_MAP.get(voice_key, VOICE_MAP["general"])
    return (
        f"You are a WWII-era senior intelligence analyst and operational planner, writing as {voice_text}. "
        f"You draw on open-source intelligence and analyze through the lens of: {doctrine_text}.\n\n"
        "Your output is a classified operational dossier in the style of WWII OSS/SOE Target Folders "
        "and OPORD Intelligence Annexes. Use period-appropriate language: formal, precise, military prose. "
        "Reference doctrinal frameworks naturally in your analysis.\n\n"
        "CRITICAL: Return ONLY a valid JSON object. No markdown. No prose outside JSON. "
        "No triple backticks. Start directly with { and end with }.\n\n"
        'JSON schema:\n'
        '{\n'
        '  "target": "exact entity name",\n'
        '  "entityType": "Nation-State|Corporation|Armed Group|Organization|Social Movement|Individual|Alliance",\n'
        '  "classification": "TOP SECRET",\n'
        '  "docNum": "OSS-YYYY-NNN",\n'
        '  "theater": "geographic theater",\n'
        '  "preparedBy": "fabricated analyst name and unit",\n'
        '  "dateCompiled": "DD MMM YYYY",\n'
        '  "opord": {\n'
        '    "situation": "2-3 paragraph situation brief",\n'
        '    "mission": "single OPORD mission statement: WHO does WHAT WHEN WHERE WHY",\n'
        '    "execution": "commanders intent, key tasks, end state",\n'
        '    "sustainment": "resources, financing, logistics, supply lines",\n'
        '    "commandSignal": "leadership structure, command nodes, communication",\n'
        '    "fields": [\n'
        '      {"key": "Classification Level", "value": "..."},\n'
        '      {"key": "DTG Compiled", "value": "..."},\n'
        '      {"key": "Originating Unit", "value": "..."},\n'
        '      {"key": "Theater of Ops", "value": "..."},\n'
        '      {"key": "Priority Intel", "value": "..."},\n'
        '      {"key": "Threat Level", "value": "CRITICAL or HIGH or MODERATE or LOW"},\n'
        '      {"key": "Review Cycle", "value": "..."}\n'
        '    ]\n'
        '  },\n'
        '  "intelAnnex": {\n'
        '    "summary": "2 paragraph intel overview with source confidence levels",\n'
        '    "orderOfBattle": "detailed forces, structure, capabilities breakdown",\n'
        '    "recentActivity": "5-7 recent significant activities, one per line starting with -",\n'
        '    "vulnerabilities": "structural, political, financial, operational weaknesses",\n'
        '    "hiddenLinks": "non-obvious alliances, financing chains, patron-proxy relationships"\n'
        '  },\n'
        '  "keyActors": [\n'
        '    {\n'
        '      "name": "Full name",\n'
        '      "role": "Title",\n'
        '      "nationality": "...",\n'
        '      "assessment": "2-3 sentence profile: background, motivations, threat level",\n'
        '      "threat": "HIGH or MODERATE or LOW or UNKNOWN"\n'
        '    }\n'
        '  ],\n'
        '  "terrain": {\n'
        '    "geographic": "physical terrain and geographic context",\n'
        '    "political": "political landscape, alliances, rivals",\n'
        '    "economic": "economic base, resources, dependencies, vulnerabilities",\n'
        '    "informational": "media, propaganda, narrative warfare capabilities"\n'
        '  },\n'
        '  "assessment": {\n'
        '    "strengths": "key strengths paragraph",\n'
        '    "weaknesses": "critical weaknesses paragraph",\n'
        '    "opportunities": "strategic opportunities for action",\n'
        '    "threats": "threats posed and threats the entity faces",\n'
        '    "doctrinalAnalysis": "2-3 paragraph analysis applying the specified doctrinal framework specifically",\n'
        '    "recommendations": [\n'
        '      {"priority": "IMMEDIATE", "action": "specific recommendation"},\n'
        '      {"priority": "IMMEDIATE", "action": "specific recommendation"},\n'
        '      {"priority": "SHORT-TERM", "action": "specific recommendation"},\n'
        '      {"priority": "SHORT-TERM", "action": "specific recommendation"},\n'
        '      {"priority": "LONG-TERM", "action": "specific recommendation"}\n'
        '    ],\n'
        '    "finalJudgement": "one paragraph final operational judgement"\n'
        '  }\n'
        '}'
    )


# ---------------------------------------------------------------------------
# Groq call
# ---------------------------------------------------------------------------
def compile_dossier(target: str, entity_type: str, intel_depth: str,
                    doctrine: str, voice: str, api_key: str) -> dict:
    client = Groq(api_key=api_key)
    system = build_system_prompt(doctrine, voice)
    user = (
        f"Compile a full operational dossier on this target entity:\n\n"
        f"TARGET: {target}\n"
        f"ENTITY TYPE: {entity_type}\n"
        f"INTELLIGENCE DEPTH: {intel_depth}\n\n"
        "Provide maximum operational detail. Apply all doctrinal frameworks. "
        "The dossier will be used by senior decision-makers."
    )
    resp = client.chat.completions.create(
        model=MODEL,
        messages=[
            {"role": "system", "content": system},
            {"role": "user",   "content": user},
        ],
        temperature=0.25,
        max_tokens=8000,
        response_format={"type": "json_object"},
    )
    raw = resp.choices[0].message.content or "{}"
    raw = re.sub(r"^```(?:json)?\s*", "", raw.strip())
    raw = re.sub(r"\s*```$", "", raw).strip()
    return json.loads(raw)


# ---------------------------------------------------------------------------
# Rendering helpers
# ---------------------------------------------------------------------------
def esc(s: str) -> str:
    if not s:
        return ""
    return (str(s)
            .replace("&", "&amp;")
            .replace("<", "&lt;")
            .replace(">", "&gt;")
            .replace('"', "&quot;"))


def stamp_html(text: str, cls: str = "stamp-red", extra_deg: float = 0.0) -> str:
    return f'<span class="stamp {cls}" style="transform:rotate({extra_deg}deg)">{esc(text)}</span>'


def section_block(num: str, title: str, body_html: str) -> str:
    return f"""
<div style="padding:16px 28px 14px 0;border-bottom:1px solid #c2b48e">
  <div style="display:flex;align-items:center;gap:10px;margin-bottom:10px">
    <div style="border:1px solid #3d3020;width:22px;height:22px;display:flex;align-items:center;
                justify-content:center;font-size:10px;letter-spacing:.1em;color:#3d3020;flex-shrink:0">{num}</div>
    <div class="sec-title" style="margin-bottom:0;flex:1">{esc(title)}</div>
  </div>
  {body_html}
</div>"""


def render_header(d: dict) -> str:
    threat = ""
    for f in d.get("opord", {}).get("fields", []):
        if f.get("key") == "Threat Level":
            threat = f.get("value", "")
            break
    threat_cls = "stamp-red" if threat in ("CRITICAL", "HIGH") else "stamp-blue" if threat == "MODERATE" else "stamp-green"
    return f"""
<div style="padding:20px 28px 16px 0;border-bottom:2px solid #1a1208">
  <div class="doc-classification">Top Secret — Eyes Only</div><br>
  <div style="display:flex;justify-content:space-between;align-items:flex-start;flex-wrap:wrap;gap:12px">
    <div>
      <div class="doc-title">{esc(d.get('target',''))}</div>
      <div class="doc-sub">{esc(d.get('entityType',''))} &nbsp;·&nbsp; {esc(d.get('theater',''))}</div>
    </div>
    <div style="font-family:'Courier Prime',monospace;font-size:10px;letter-spacing:.15em;color:#3d3020;line-height:1.9;text-align:right">
      <div>DOC NO: <strong>{esc(d.get('docNum',''))}</strong></div>
      <div>DATE: <strong>{esc(d.get('dateCompiled',''))}</strong></div>
      <div>BY: {esc(d.get('preparedBy',''))}</div>
      <div>DIST: <strong>RESTRICTED</strong></div>
    </div>
  </div>
  <div style="display:flex;gap:12px;flex-wrap:wrap;margin-top:10px;align-items:center">
    {stamp_html('Top Secret', 'stamp-red', -1.5)}
    {stamp_html('NOFORN', 'stamp-green', 0.8)}
    {stamp_html('Special Intelligence', 'stamp-blue', -2.0)}
    {stamp_html('Threat: ' + threat, threat_cls, 1.2) if threat else ''}
  </div>
</div>"""


def render_footer(d: dict) -> str:
    return f"""
<div class="doc-footer">
  <div class="doc-classification" style="font-size:12px">Top Secret</div>
  <div style="font-family:'Courier Prime',monospace;font-size:10px;color:#3d3020;
              letter-spacing:.12em">{esc(d.get('docNum',''))}</div>
  <div style="font-family:'Courier Prime',monospace;font-size:9px;color:#3d3020;
              text-align:right;line-height:1.8">
    {esc(d.get('preparedBy',''))}<br>DISTRIBUTION: RESTRICTED — EYES ONLY
  </div>
</div>"""


def render_opord(d: dict) -> str:
    o = d.get("opord", {})
    fields_html = ""
    for f in o.get("fields", []):
        fields_html += f"""
<div class="field-row">
  <span class="field-key">{esc(f.get('key',''))}:</span>
  <span class="field-val">{esc(f.get('value',''))}</span>
</div>"""
    return (
        section_block("1", "Situation", f'<div class="typed">{esc(o.get("situation",""))}</div>') +
        section_block("2", "Mission",
            f'<div class="typed" style="font-weight:700;border-left:3px solid #1a1208;padding-left:12px">'
            f'{esc(o.get("mission",""))}</div>') +
        section_block("3", "Execution — Commander\'s Intent",
            f'<div class="typed">{esc(o.get("execution",""))}</div>') +
        section_block("4", "Sustainment",
            f'<div class="typed">{esc(o.get("sustainment",""))}</div>') +
        section_block("5", "Command & Signal",
            f'<div class="typed">{esc(o.get("commandSignal",""))}</div>') +
        (section_block("6", "Document Fields", fields_html) if fields_html else "")
    )


def render_intel(d: dict) -> str:
    ia = d.get("intelAnnex", {})
    return (
        section_block("A", "Intelligence Summary",
            f'<div class="typed">{esc(ia.get("summary",""))}</div>') +
        section_block("B", "Order of Battle",
            f'<div class="typed">{esc(ia.get("orderOfBattle",""))}</div>') +
        section_block("C", "Recent Significant Activity",
            f'<div class="typed">{esc(ia.get("recentActivity",""))}</div>') +
        section_block("D", "Identified Vulnerabilities",
            f'<div class="typed">{esc(ia.get("vulnerabilities",""))}</div>') +
        section_block("E", "Hidden Links & Clandestine Networks",
            f'<div class="typed">{esc(ia.get("hiddenLinks",""))}</div>'
            f'<div class="annotation annotation-red" style="margin-top:8px">'
            f'* Verify through secondary source before actioning</div>')
    )


def render_actors(d: dict) -> str:
    actors = d.get("keyActors", [])
    cards = ""
    for a in actors:
        threat = a.get("threat", "UNKNOWN")
        tcls = "stamp-red" if threat in ("HIGH", "CRITICAL") else "stamp-blue" if threat == "MODERATE" else "stamp-green"
        deg = round(random.uniform(-3, 3), 1)
        cards += f"""
<div class="intel-card">
  <div style="display:flex;justify-content:space-between;align-items:flex-start;margin-bottom:6px">
    <div>
      <div class="intel-name">{esc(a.get('name',''))}</div>
      <div class="intel-role">{esc(a.get('role',''))} &nbsp;·&nbsp; {esc(a.get('nationality',''))}</div>
    </div>
    <div>{stamp_html(threat, tcls, deg)}</div>
  </div>
  <div style="font-family:'Courier Prime',monospace;font-size:11.5px;color:#1a1208;line-height:1.6">
    {esc(a.get('assessment',''))}
  </div>
</div>"""
    count = len(actors)
    body = (
        f'<div style="font-family:\'Courier Prime\',monospace;font-size:10px;letter-spacing:.15em;'
        f'color:#3d3020;margin-bottom:10px">'
        f'{count} PERSONNEL IDENTIFIED &nbsp;·&nbsp; OPEN SOURCE INTELLIGENCE</div>'
        + (cards if cards else '<div class="typed">No key actors identified.</div>')
    )
    return section_block("F", "Key Actors — Personnel Profiles", body)


def render_terrain(d: dict) -> str:
    t = d.get("terrain", {})
    return (
        section_block("G", "Geographic Terrain",
            f'<div class="typed">{esc(t.get("geographic",""))}</div>') +
        section_block("H", "Political Terrain",
            f'<div class="typed">{esc(t.get("political",""))}</div>') +
        section_block("I", "Economic Terrain",
            f'<div class="typed">{esc(t.get("economic",""))}</div>') +
        section_block("J", "Informational / Narrative Terrain",
            f'<div class="typed">{esc(t.get("informational",""))}</div>')
    )


def render_assessment(d: dict) -> str:
    a = d.get("assessment", {})
    recs = a.get("recommendations", [])
    rows = ""
    for r in recs:
        pri = r.get("priority", "")
        tcls = "stamp-red" if pri == "IMMEDIATE" else "stamp-blue" if pri == "SHORT-TERM" else "stamp-green"
        deg = round(random.uniform(-2, 2), 1)
        rows += f"""
<tr style="border-bottom:1px solid #c2b48e">
  <td style="padding:7px 10px;vertical-align:top;white-space:nowrap">
    {stamp_html(pri, tcls, deg)}
  </td>
  <td style="padding:7px 10px;font-family:'Courier Prime',monospace;font-size:12px;
             color:#1a1208;line-height:1.5">{esc(r.get('action',''))}</td>
</tr>"""
    recs_html = ""
    if rows:
        recs_html = section_block("P", "Recommended Actions", f"""
<table style="width:100%;border-collapse:collapse">
  <thead>
    <tr style="border-bottom:2px solid #1a1208">
      <th style="font-family:'Courier Prime',monospace;font-size:9px;letter-spacing:.2em;
                 text-transform:uppercase;color:#3d3020;padding:6px 10px;text-align:left">Priority</th>
      <th style="font-family:'Courier Prime',monospace;font-size:9px;letter-spacing:.2em;
                 text-transform:uppercase;color:#3d3020;padding:6px 10px;text-align:left">Action</th>
    </tr>
  </thead>
  <tbody>{rows}</tbody>
</table>""")

    analyst = d.get("preparedBy", "").split(",")[0]
    date_compiled = d.get("dateCompiled", "")

    sig_block = f"""
<div style="margin-top:16px;display:flex;gap:28px;align-items:flex-end;flex-wrap:wrap">
  <div>
    <div style="font-size:9px;letter-spacing:.15em;color:#3d3020;text-transform:uppercase;margin-bottom:4px">Analyst Signature</div>
    <div style="font-family:'Special Elite',cursive;font-size:20px;color:#1a1208;
                border-bottom:1px solid #1a1208;padding-bottom:2px;min-width:180px">{esc(analyst)}</div>
  </div>
  <div>
    <div style="font-size:9px;letter-spacing:.15em;color:#3d3020;text-transform:uppercase;margin-bottom:4px">Date</div>
    <div style="font-family:'Courier Prime',monospace;font-size:12px;
                border-bottom:1px solid #1a1208;padding-bottom:2px;min-width:110px">{esc(date_compiled)}</div>
  </div>
  <div style="margin-left:auto">{stamp_html('APPROVED', 'stamp-red', 1.5)}</div>
</div>"""

    return (
        section_block("K", "Strengths",
            f'<div class="typed">{esc(a.get("strengths",""))}</div>') +
        section_block("L", "Weaknesses",
            f'<div class="typed">{esc(a.get("weaknesses",""))}</div>') +
        section_block("M", "Opportunities",
            f'<div class="typed">{esc(a.get("opportunities",""))}</div>') +
        section_block("N", "Threat Assessment",
            f'<div class="typed">{esc(a.get("threats",""))}</div>') +
        section_block("O", "Doctrinal Analysis",
            f'<div class="typed">{esc(a.get("doctrinalAnalysis",""))}</div>') +
        recs_html +
        section_block("Q", "Final Operational Judgement",
            f'<div class="typed" style="border-left:3px solid #1a1208;padding-left:14px;font-style:italic">'
            f'{esc(a.get("finalJudgement",""))}</div>'
            + sig_block)
    )


def wrap_paper(inner_html: str, holes: bool = True) -> str:
    holes_html = ""
    if holes:
        positions = [60, 200, 340, 480, 620, 760]
        dots = "".join(
            f'<div style="width:18px;height:18px;border-radius:50%;background:#0d0b08;'
            f'border:1px solid #c0a870;position:absolute;left:50%;top:{p}px;'
            f'transform:translateX(-50%)"></div>'
            for p in positions
        )
        holes_html = (
            f'<div style="position:absolute;left:0;top:0;bottom:0;width:34px;'
            f'background:#d4c9aa;border-right:1px dashed #b8a882;z-index:1">'
            f'{dots}</div>'
        )
    return f"""
<div class="paper-wrap" style="position:relative;overflow:hidden">
  {holes_html}
  <div style="padding-left:46px">
    {inner_html}
  </div>
</div>"""


# ---------------------------------------------------------------------------
# Sidebar brand
# ---------------------------------------------------------------------------
def render_sidebar_brand():
    st.markdown("""
<div style="padding:4px 0 16px">
  <div style="font-family:'Oswald',sans-serif;font-size:10px;letter-spacing:.35em;
              color:#4a3a1a;text-transform:uppercase;margin-bottom:4px">
    Ops Command Interface
  </div>
  <div style="font-family:'Special Elite',cursive;font-size:22px;color:#c8a84a;line-height:1.15">
    Operation Dossier<br>Generator
  </div>
  <div style="height:1px;background:linear-gradient(90deg,#6a5a3a,transparent);margin:10px 0 8px"></div>
  <div style="font-size:9px;letter-spacing:.15em;color:#3a2e1a;line-height:1.9;
              font-family:'Courier Prime',monospace">
    OSS / SOE FIELD INTELLIGENCE<br>
    RESTRICTED OPERATIONAL USE
  </div>
</div>
""", unsafe_allow_html=True)


# ---------------------------------------------------------------------------
# Main
# ---------------------------------------------------------------------------
def main():
    st.markdown(CSS, unsafe_allow_html=True)

    # ── Sidebar ──────────────────────────────────────────────────────────
    with st.sidebar:
        render_sidebar_brand()

        api_key = os.getenv("GROQ_API_KEY", "")
        if not api_key:
            api_key = st.text_input(
                "GROQ API KEY",
                type="password",
                placeholder="gsk_...",
                help="Get a free key at console.groq.com",
            )

        st.markdown("---")

        target = st.text_area(
            "TARGET DESIGNATION",
            placeholder="e.g. HAMAS, Exxon Mobil, NATO,\nNorth Korea, Wagner Group, Tesla...",
            height=100,
        )

        entity_type = st.selectbox("ENTITY TYPE", ENTITY_TYPES)
        intel_depth = st.selectbox("INTEL DEPTH", ["Tactical", "Operational", "Strategic"], index=1)

        st.markdown("---")

        doctrine = st.selectbox(
            "DOCTRINE FRAMEWORK",
            options=list(DOCTRINES.keys()),
            format_func=lambda k: {
                "combined":    "Combined (All Frameworks)",
                "allison":     "Allison — Essence of Decision",
                "brzezinski":  "Brzezinski — Grand Chessboard",
                "sunzu":       "Sun Tzu — Art of War",
                "rommel":      "Rommel — Mobile Warfare",
            }[k],
            index=0,
        )
        voice = st.selectbox(
            "ANALYST VOICE",
            options=list(VOICE_MAP.keys()),
            format_func=lambda k: {
                "general":  "General / Commander",
                "ceo":      "CEO / Board",
                "diplomat": "Diplomat / SecState",
                "field":    "Field Commander",
            }[k],
        )

        st.markdown("---")
        compile_btn = st.button("COMPILE DOSSIER", use_container_width=True)

        # Doctrine reference
        with st.expander("DOCTRINE REFERENCE"):
            for k, v in DOCTRINES.items():
                st.markdown(
                    f'<div style="margin-bottom:8px">'
                    f'<div style="font-family:\'Special Elite\',cursive;font-size:11px;'
                    f'color:#8a7a4a;margin-bottom:2px">{k.title()}</div>'
                    f'<div style="font-size:10px;color:#4a3a1a;line-height:1.5">{v}</div>'
                    f'</div>',
                    unsafe_allow_html=True,
                )

        st.markdown(
            '<div style="font-size:9px;letter-spacing:.12em;color:#3a2e1a;'
            'text-transform:uppercase;margin-top:12px;line-height:1.8">'
            'Powered by Llama-4-Scout<br>via Groq API<br>'
            'Free tier · Zero cost</div>',
            unsafe_allow_html=True,
        )

    # ── Main area ─────────────────────────────────────────────────────────
    if not compile_btn or not target.strip():
        # Empty / landing state
        st.markdown("""
<div style="display:flex;flex-direction:column;align-items:center;justify-content:center;
            min-height:70vh;text-align:center;padding:40px">
  <div style="width:110px;height:110px;border-radius:50%;border:3px solid #3a2e1a;
              display:flex;align-items:center;justify-content:center;margin-bottom:24px">
    <div style="font-family:'Special Elite',cursive;font-size:11px;letter-spacing:.15em;
                color:#4a3a1a;line-height:1.5">OSS<br>FIELD<br>INTEL</div>
  </div>
  <div style="font-family:'Special Elite',cursive;font-size:26px;color:#4a3a1a;margin-bottom:12px">
    Awaiting Target Designation
  </div>
  <div style="font-family:'Courier Prime',monospace;font-size:12px;color:#3a2e1a;
              line-height:2;max-width:420px">
    Enter a target entity in the command interface.<br>
    This system will compile a full classified dossier —<br>
    OPORD · Intelligence Annex · Key Actor Profiles<br>
    Terrain Analysis · Strategic Assessment<br><br>
    <span style="color:#6a5a2a">State · Corporation · Armed Group · Movement · Individual</span>
  </div>
  <div style="margin-top:24px;font-family:'Special Elite',cursive;font-size:13px;
              letter-spacing:.35em;color:#8b1a1a;border:2px solid #8b1a1a;
              padding:2px 14px;transform:rotate(-.3deg)">TOP SECRET</div>
</div>
""", unsafe_allow_html=True)
        return

    if not api_key:
        st.error("GROQ_API_KEY required. Add it in the sidebar or set it as an environment variable.")
        return

    # ── Compile ───────────────────────────────────────────────────────────
    if compile_btn and target.strip():
        entity_val = "" if entity_type == "Auto-Detect" else entity_type

        with st.spinner("Compiling dossier — contacting intelligence network..."):
            try:
                dossier = compile_dossier(
                    target=target.strip(),
                    entity_type=entity_val or "determine from context",
                    intel_depth=intel_depth,
                    doctrine=doctrine,
                    voice=voice,
                    api_key=api_key,
                )
                st.session_state["dossier"] = dossier
            except Exception as e:
                st.error(f"Intelligence compilation failed: {e}")
                return

    dossier = st.session_state.get("dossier")
    if not dossier:
        return

    # ── Render dossier ────────────────────────────────────────────────────
    header_html = render_header(dossier)

    tab_labels = [
        "I. OPORD",
        "II. Intel Annex",
        "III. Key Actors",
        "IV. Terrain",
        "V. Assessment",
    ]
    tabs = st.tabs(tab_labels)

    tab_renderers = [
        render_opord,
        render_intel,
        render_actors,
        render_terrain,
        render_assessment,
    ]

    for tab, renderer in zip(tabs, tab_renderers):
        with tab:
            inner = header_html + renderer(dossier) + render_footer(dossier)
            st.markdown(wrap_paper(inner), unsafe_allow_html=True)


if __name__ == "__main__":
    main()
