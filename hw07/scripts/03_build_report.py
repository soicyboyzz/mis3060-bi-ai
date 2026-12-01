"""HW7 Parts B-C - write the two report pages into a copy of ICE12.pbix.

ICE12.pbix stores its report in the PBIR format (Report/definition/*.json inside the
.pbix zip). This script copies the .pbix, replaces the empty "Page 1" with:

  Page 1  Growth Drivers   - year + risk-profile slicers, 4 KPI cards with subtitles,
                             the Market Change caveat, a waterfall bridge, and the
                             flows/market split by client tier and by region
  Page 2  Segment Detail   - drill-through on dim_client[client_tier] (Keep all filters
                             on), back button, dynamic subtitle, 5 KPI cards, monthly
                             AUM trend, top-10 client table with conditional formatting

and leaves the data model untouched. Titles and alt text are bound to measures (fx);
the measures themselves are added by scripts/02_apply_model.ps1 once the file is open.

Usage (from the repository root):
    python hw07/scripts/03_build_report.py <ICE12.pbix> <output.pbix>
"""
import json
import shutil
import sys
import zipfile
from pathlib import Path

SRC, OUT = Path(sys.argv[1]), Path(sys.argv[2])
VC = "https://developer.microsoft.com/json-schemas/fabric/item/report/definition/visualContainer/2.14.0/schema.json"
PAGE = "https://developer.microsoft.com/json-schemas/fabric/item/report/definition/page/2.1.0/schema.json"
PAGES = "https://developer.microsoft.com/json-schemas/fabric/item/report/definition/pagesMetadata/1.1.0/schema.json"

ACCENT, MARKET, GREY, INK, MUTED = "#E69F00", "#0072B2", "#9AA5B1", "#1F2933", "#52606D"
W, H = 1920, 1080


# ------------------------------------------------------------------ expressions
def lit(v):
    """Literal for a formatting property: str -> 'text', bool, int -> L, float -> D."""
    if isinstance(v, bool):
        s = "true" if v else "false"
    elif isinstance(v, int):
        s = f"{v}L"
    elif isinstance(v, float):
        s = f"{v}D"
    else:
        s = "'" + v.replace("'", "''") + "'"
    return {"expr": {"Literal": {"Value": s}}}


def color(hex_):
    return {"solid": {"color": lit(hex_)}}


def mref(name):
    return {"Measure": {"Expression": {"SourceRef": {"Entity": "_Measures"}}, "Property": name}}


def cref(table, col):
    return {"Column": {"Expression": {"SourceRef": {"Entity": table}}, "Property": col}}


def fx(name):
    return {"expr": mref(name)}


def proj(field, display=None):
    if "Measure" in field:
        ent, prop = "_Measures", field["Measure"]["Property"]
    else:
        ent, prop = field["Column"]["Expression"]["SourceRef"]["Entity"], field["Column"]["Property"]
    p = {"field": field, "queryRef": f"{ent}.{prop}", "nativeQueryRef": prop}
    if display:
        p["displayName"] = display
    return p


def qref(field):
    return proj(field)["queryRef"]


def in_filter(entity, col, values):
    return {"Version": 2, "From": [{"Name": "f", "Entity": entity, "Type": 0}],
            "Where": [{"Condition": {"In": {
                "Expressions": [{"Column": {"Expression": {"SourceRef": {"Source": "f"}}, "Property": col}}],
                "Values": [[{"Literal": {"Value": v}}] for v in values]}}}]}


# ------------------------------------------------------------------- containers
_counter = [0]


def vid(prefix):
    _counter[0] += 1
    return f"{prefix}{_counter[0]:02d}".ljust(20, "0")[:20]


def container(name, x, y, w, h, visual, title=None, subtitle=None, alt=None, filters=None, tab=0):
    vco = visual.setdefault("visualContainerObjects", {})
    if title is not None:
        tprops = {"show": lit(True), "fontSize": lit(13.0), "bold": lit(True), "fontColor": color(INK)}
        tprops["text"] = fx(title) if title.startswith("=") is False and title in MEASURE_TITLES else lit(title)
        vco["title"] = [{"properties": tprops}]
    else:
        vco.setdefault("title", [{"properties": {"show": lit(False)}}])
    if subtitle is not None:
        sprops = {"show": lit(True), "fontSize": lit(10.0), "fontColor": color(MUTED)}
        sprops["text"] = fx(subtitle) if subtitle in MEASURE_TITLES else lit(subtitle)
        vco["subTitle"] = [{"properties": sprops}]
    if alt is not None:
        vco["general"] = [{"properties": {"altText": fx(alt) if alt in MEASURE_TITLES else lit(alt)}}]
    vc = {"$schema": VC, "name": name,
          "position": {"x": x, "y": y, "z": tab, "height": h, "width": w, "tabOrder": tab},
          "visual": visual}
    if filters:
        vc["filterConfig"] = {"filters": filters}
    return vc


# measures that are used as text (titles, subtitles, alt text)
MEASURE_TITLES = {
    "Title Bridge", "Title Tier Split", "Title Region Split", "Title Segment", "Title Segment Trend",
    "Sub Ending AUM", "Sub Net Flows", "Sub Market Change", "Sub Organic Growth", "Alpha Signal",
    "Alt Card Ending AUM", "Alt Card Net Flows", "Alt Card Market Change", "Alt Card Organic Growth",
    "Alt Waterfall", "Alt Tier Split", "Alt Region Split", "Alt Segment Cards", "Alt Segment Trend", "Alt Top 10",
    "Title Bridge Segment", "Title Top 10", "Alt Segment Waterfall",
    "Alt Seg Ending AUM", "Alt Seg Clients", "Alt Seg Avg AUM", "Alt Seg Fee Yield", "Alt Seg Alpha",
}


# ---------------------------------------------------------------------- visuals
def textbox(paragraphs):
    return {"visualType": "textbox", "objects": {"general": [{"properties": {"paragraphs": paragraphs}}]},
            "drillFilterOtherVisuals": True}


def run(text, size="11pt", bold=False, col=INK, italic=False):
    style = {"fontSize": size, "color": col}
    if bold:
        style["fontWeight"] = "bold"
    if italic:
        style["fontStyle"] = "italic"
    return {"value": text, "textStyle": style}


def slicer(table, col, mode, single, selected=None):
    objects = {
        "data": [{"properties": {"mode": lit(mode)}}],
        "selection": [{"properties": {"singleSelect": lit(single), "strictSingleSelect": lit(single)}}],
        "header": [{"properties": {"show": lit(True), "fontColor": color(INK), "textSize": lit(11.0)}}],
        "items": [{"properties": {"textSize": lit(11.0)}}],
    }
    if selected is not None:
        objects["general"] = [{"properties": {"filter": {"filter": in_filter(table, col, selected)}}}]
    return {"visualType": "slicer",
            "query": {"queryState": {"Values": {"projections": [proj(cref(table, col))]}}},
            "objects": objects, "drillFilterOtherVisuals": True}


def card(measure, display_units=0.0, precision=None):
    labels = {"color": color(INK), "fontSize": lit(26.0), "labelDisplayUnits": lit(display_units)}
    if precision is not None:
        labels["labelPrecision"] = lit(precision)
    return {"visualType": "card",
            "query": {"queryState": {"Values": {"projections": [proj(mref(measure))]}}},
            "objects": {"labels": [{"properties": labels}],
                        "categoryLabels": [{"properties": {"show": lit(False)}}]},
            "drillFilterOtherVisuals": True}


def text_card(measure, size=16.0, col=INK):
    v = card(measure)
    v["objects"]["labels"][0]["properties"]["fontSize"] = lit(size)
    v["objects"]["labels"][0]["properties"]["color"] = color(col)
    return v


def waterfall():
    step = cref("Bridge Step", "Step")
    return {"visualType": "waterfallChart",
            "query": {"queryState": {
                "Category": {"projections": [proj(step, "Bridge step")]},
                "Y": {"projections": [proj(mref("Bridge Value"), "AUM ($)")]},
                "Tooltips": {"projections": [proj(mref("Market Share of Growth")), proj(mref("Organic Growth Rate")),
                                             proj(mref("Market Change Rate"))]}},
                "sortDefinition": {"sort": [{"field": step, "direction": "Ascending"}], "isDefaultSort": False}},
            "objects": {
                "sentimentColors": [{"properties": {"increaseFill": color(MARKET), "decreaseFill": color(ACCENT),
                                                    "totalFill": color(GREY)}}],
                "labels": [{"properties": {"show": lit(True), "labelDisplayUnits": lit(1e6), "labelPrecision": lit(1),
                                           "color": color(INK), "fontSize": lit(11.0)}}],
                "valueAxis": [{"properties": {"start": lit(0.0), "showAxisTitle": lit(False), "gridlineShow": lit(False)}}],
                "categoryAxis": [{"properties": {"showAxisTitle": lit(False)}}],
                "legend": [{"properties": {"show": lit(False)}}]},
            "drillFilterOtherVisuals": True}


def split_bar(table, col, flow_labels=True):
    cat = cref(table, col)
    org, mkt, yoy = mref("Organic Growth Rate"), mref("Market Change Rate"), mref("AUM YoY %")
    return {"visualType": "barChart",
            "query": {"queryState": {
                "Category": {"projections": [proj(cat, col.replace("_", " ").title())]},
                "Y": {"projections": [proj(org, "Net flows (% of prior-year AUM)"),
                                      proj(mkt, "Market change (% of prior-year AUM)")]},
                "Tooltips": {"projections": [proj(yoy), proj(mref("Net Flows")), proj(mref("Market Change")),
                                             proj(mref("Ending AUM LY")), proj(mref("Ending AUM"))]}},
                "sortDefinition": {"sort": [{"field": yoy, "direction": "Descending"}], "isDefaultSort": False}},
            "objects": {
                "dataPoint": [{"properties": {"fill": color(ACCENT)}, "selector": {"metadata": qref(org)}},
                              {"properties": {"fill": color(MARKET)}, "selector": {"metadata": qref(mkt)}}],
                "labels": [{"properties": {"show": lit(True), "labelPrecision": lit(1), "color": color("#FFFFFF"),
                                           "fontSize": lit(10.0)}}]
                + ([] if flow_labels else [{"properties": {"show": lit(False)}, "selector": {"metadata": qref(org)}}]),
                "totals": [{"properties": {"show": lit(True)}}],
                "valueAxis": [{"properties": {"start": lit(0.0), "showAxisTitle": lit(False), "gridlineShow": lit(False),
                                              "show": lit(False)}}],
                "categoryAxis": [{"properties": {"showAxisTitle": lit(False), "fontSize": lit(11.0)}}],
                "legend": [{"properties": {"show": lit(True), "position": lit("Top"), "showTitle": lit(False)}}]},
            "drillFilterOtherVisuals": True}


def trend():
    d = cref("dim_date", "date")
    return {"visualType": "lineChart",
            "query": {"queryState": {
                "Category": {"projections": [proj(d, "Month")]},
                "Y": {"projections": [proj(mref("Ending AUM")), proj(mref("Ending AUM LY"), "Same month last year")]}},
                "sortDefinition": {"sort": [{"field": d, "direction": "Ascending"}], "isDefaultSort": False}},
            "objects": {
                "dataPoint": [{"properties": {"fill": color(MARKET)}, "selector": {"metadata": "_Measures.Ending AUM"}},
                              {"properties": {"fill": color(GREY)}, "selector": {"metadata": "_Measures.Ending AUM LY"}}],
                "lineStyles": [{"properties": {"strokeWidth": lit(3), "showMarker": lit(True)}}],
                "categoryAxis": [{"properties": {"axisType": lit("Scalar"), "showAxisTitle": lit(False)}}],
                "valueAxis": [{"properties": {"showAxisTitle": lit(True), "titleText": lit("Ending AUM"),
                                              "labelDisplayUnits": lit(1e9)}}],
                "legend": [{"properties": {"show": lit(True), "position": lit("Top")}}]},
            "drillFilterOtherVisuals": True}


def top10_table():
    client = cref("dim_client", "Client")
    aum, yoy, alpha = mref("Ending AUM"), mref("AUM YoY %"), mref("AUM-Weighted Alpha")
    return {"visualType": "tableEx",
            "query": {"queryState": {"Values": {"projections": [
                proj(client), proj(cref("dim_advisor", "Advisor")), proj(aum), proj(yoy, "AUM YoY %"),
                proj(alpha, "Alpha (YTD, vs benchmark)")]}},
                "sortDefinition": {"sort": [{"field": aum, "direction": "Descending"}], "isDefaultSort": False}},
            "objects": {
                "columnFormatting": [{"properties": {"dataBars": {
                    "positiveColor": color("#D5DBE1"), "negativeColor": color(ACCENT), "axisColor": color(GREY),
                    "reverseDirection": lit(False), "hideText": lit(False)}}, "selector": {"metadata": qref(aum)}}],
                "total": [{"properties": {"totals": lit(False)}}],
                "columnHeaders": [{"properties": {"fontSize": lit(11.0), "bold": lit(True)}}],
                "values_fontsize": []},
            "drillFilterOtherVisuals": True}


def top10_filter():
    """Visual-level Top N filter: Client, top 10 by [Ending AUM]."""
    return {"name": "top10ClientsByAum", "field": cref("dim_client", "Client"), "type": "TopN",
            "filter": {"Version": 2,
                       "From": [{"Name": "subquery", "Expression": {"Subquery": {"Query": {
                           "Version": 2,
                           "From": [{"Name": "d", "Entity": "dim_client", "Type": 0},
                                    {"Name": "m", "Entity": "_Measures", "Type": 0}],
                           "Select": [{"Column": {"Expression": {"SourceRef": {"Source": "d"}}, "Property": "Client"},
                                       "Name": "field"}],
                           "OrderBy": [{"Direction": 2, "Expression": {"Measure": {
                               "Expression": {"SourceRef": {"Source": "m"}}, "Property": "Ending AUM"}}}],
                           "Top": 10}}}, "Type": 2},
                                {"Name": "d", "Entity": "dim_client", "Type": 0}],
                       "Where": [{"Condition": {"In": {
                           "Expressions": [{"Column": {"Expression": {"SourceRef": {"Source": "d"}}, "Property": "Client"}}],
                           "Table": {"SourceRef": {"Source": "subquery"}}}}}]},
            "howCreated": "User"}


def back_button():
    return {"visualType": "actionButton",
            "objects": {"icon": [{"properties": {"shapeType": lit("back"), "lineColor": color(INK)},
                                  "selector": {"id": "default"}}],
                        "fill": [{"properties": {"show": lit(True), "fillColor": color("#FFFFFF"), "transparency": lit(0.0)},
                                  "selector": {"id": "default"}}],
                        "outline": [{"properties": {"show": lit(True), "lineColor": color(GREY)}, "selector": {"id": "default"}}],
                        "text": [{"properties": {"show": lit(True), "text": lit("Back to Growth Drivers"),
                                                 "fontColor": color(INK)}, "selector": {"id": "default"}}]},
            "visualContainerObjects": {"visualLink": [{"properties": {"show": lit(True), "type": lit("Back")}}]},
            "drillFilterOtherVisuals": True}


# ------------------------------------------------------------------------ pages
def s(v):  # wireframe units (160 x 90, origin bottom-left) -> page pixels (1920 x 1080, origin top-left)
    return v * 12


def box(x, y, w, h):
    return s(x), s(90 - y - h), s(w), s(h)


P1, P2 = "growthdrivers0000001", "segmentdetail0000002"
page1, page2 = [], []

page1.append(container(vid("hdr"), 24, 12, 1872, 84, textbox([
    {"textRuns": [run("Where did AUM growth come from: markets or new money?", "20pt", True)]},
    {"textRuns": [run("Wildcat Capital  |  for the managing director  |  growth split by client tier and advisor region", "11pt", col=MUTED)]}]),
    alt="Page header: where AUM growth came from, markets or new money, by client tier and region.", tab=0))
YEAR_NOT_BLANK = {  # the inactive client_since relationship adds a (Blank) member to dim_date; hide it
    "name": "yearNotBlank", "field": cref("dim_date", "year"), "type": "Advanced", "howCreated": "User",
    "filter": {"Version": 2, "From": [{"Name": "d", "Entity": "dim_date", "Type": 0}],
               "Where": [{"Condition": {"Not": {"Expression": {"Comparison": {
                   "ComparisonKind": 0,
                   "Left": {"Column": {"Expression": {"SourceRef": {"Source": "d"}}, "Property": "year"}},
                   "Right": {"Literal": {"Value": "null"}}}}}}}]}}
page1.append(container(vid("slyear"), *box(2, 72, 28, 8), slicer("dim_date", "year", "Dropdown", True, ["2024L"]),
                       alt="Year slicer, single select. Saved with 2024 selected.", filters=[YEAR_NOT_BLANK], tab=1))
page1.append(container(vid("slrisk"), *box(2, 62, 28, 8), slicer("dim_client", "risk_profile", "Dropdown", False),
                       alt="Risk profile slicer, multi-select dropdown. No selection means all risk profiles.", tab=2))
for i, (meas, title, sub, alt, x) in enumerate([
        ("Ending AUM", "Ending AUM", "Sub Ending AUM", "Alt Card Ending AUM", 32),
        ("Net Flows", "Net flows", "Sub Net Flows", "Alt Card Net Flows", 64),
        ("Market Change", "Market change", "Sub Market Change", "Alt Card Market Change", 96),
        ("Organic Growth Rate", "Organic growth rate", "Sub Organic Growth", "Alt Card Organic Growth", 128)]):
    v = card(meas, 0.0, 2 if meas == "Organic Growth Rate" else 2)
    if meas == "Net Flows":
        v["objects"]["labels"][0]["properties"]["fontSize"] = lit(26.0)
        v["objects"]["labels"][0]["properties"]["color"] = color(ACCENT)
    page1.append(container(vid("kpi"), *box(x, 68, 31 if x < 128 else 30, 12), v, title=title, subtitle=sub, alt=alt, tab=3 + i))
page1.append(container(vid("caveat"), *box(32, 58, 126, 8), textbox([{"textRuns": [
    run("About Market Change: ", "11pt", True),
    run("Market Change = (Ending AUM - Ending AUM LY) - Net Flows. It is the part of the year's AUM change that net "
        "new money does not explain: investment performance plus fees debited, dividends and other cash effects. "
        "It is a residual, not a measured investment return.", "11pt")]}]),
    alt="Caveat: Market Change is the AUM change not explained by net flows, including performance, fees and other "
        "cash effects; it is a residual, not a measured return.", tab=7))
page1.append(container(vid("bridge"), *box(2, 9, 60, 47), waterfall(), title="Title Bridge",
                       subtitle="Dec prior-year AUM + net flows + market change = Dec AUM (Total), labels in $M",
                       alt="Alt Waterfall", tab=8))
page1.append(container(vid("tier"), *box(64, 33, 94, 23), split_bar("dim_client", "client_tier"), title="Title Tier Split",
                       subtitle="AUM growth as % of prior-year AUM, split into net flows (orange) and market change (blue). "
                                "Right-click a tier to drill through.",
                       alt="Alt Tier Split", tab=9))
page1.append(container(vid("region"), *box(64, 9, 94, 22), split_bar("dim_advisor", "region", flow_labels=False), title="Title Region Split",
                       subtitle="Same split by advisor region. Net-flows segments are too thin to label: hover for values.",
                       alt="Alt Region Split", tab=10))

# Page 2 - drill-through
page2.append(container(vid("back"), *box(2, 80, 14, 8), back_button(),
                       alt="Back button: returns to the Growth Drivers page.", tab=0))
page2.append(container(vid("seghdr"), *box(18, 80, 140, 8), text_card("Title Segment", 20.0), alt="Title Segment", tab=1))
for i, (meas, title, sub, x, w, alt) in enumerate([
        ("Ending AUM", "Ending AUM", None, 2, 30, "Alt Seg Ending AUM"),
        ("Ending Clients", "Ending clients", None, 33, 30, "Alt Seg Clients"),
        ("Avg AUM per Client", "Avg AUM per client", None, 64, 30, "Alt Seg Avg AUM"),
        ("Fee Yield (bps)", "Fee yield (bps)", None, 95, 30, "Alt Seg Fee Yield"),
        ("AUM-Weighted Alpha", "AUM-weighted alpha (YTD)", "Alpha Signal", 126, 32, "Alt Seg Alpha")]):
    page2.append(container(vid("segkpi"), *box(x, 66, w, 12), card(meas, 0.0, 2), title=title, subtitle=sub,
                           alt=alt, tab=2 + i))
page2.append(container(vid("trend"), *box(2, 9, 48, 55), trend(), title="Title Segment Trend",
                       subtitle="Monthly ending AUM (a balance at each month's snapshot) vs the same month last year",
                       alt="Alt Segment Trend", tab=7))
page2.append(container(vid("segbridge"), *box(51, 9, 32, 55), waterfall(), title="Title Bridge Segment",
                       subtitle="This tier: Dec prior-year AUM + net flows + market change = Dec AUM (Total), $M",
                       alt="Alt Segment Waterfall", tab=8))
page2.append(container(vid("top10"), *box(84, 9, 74, 55), top10_table(), title="Title Top 10",
                       subtitle="Ranked by ending AUM (data bars). Alpha is year-to-date vs benchmark; a minus sign means behind",
                       alt="Alt Top 10", filters=[top10_filter()], tab=9))

# drop helper-only keys
for v in page1 + page2:
    v["visual"].get("objects", {}).pop("values_fontsize", None)

page1_json = {"$schema": PAGE, "name": P1, "displayName": "Growth Drivers", "displayOption": "FitToPage",
              "height": H, "width": W}
DT_FILTER = "drillTier"
page2_json = {"$schema": PAGE, "name": P2, "displayName": "Segment Detail", "displayOption": "FitToPage",
              "height": H, "width": W, "type": "Drillthrough", "visibility": "HiddenInViewMode",
              "pageBinding": {"name": "segmentDetailBinding", "type": "Drillthrough", "referenceScope": "Default",
                              "acceptsFilterContext": "Default",
                              "parameters": [{"name": "tierParam", "boundFilter": DT_FILTER,
                                              "fieldExpr": cref("dim_client", "client_tier")}]},
              "filterConfig": {"filters": [{"name": DT_FILTER, "field": cref("dim_client", "client_tier"),
                                            "type": "Categorical", "howCreated": "Drillthrough"}]}}
pages_json = {"$schema": PAGES, "pageOrder": [P1, P2], "activePageName": P1}

# ------------------------------------------------------------------------ write
OUT.parent.mkdir(parents=True, exist_ok=True)
tmp = OUT.with_suffix(".tmp")
with zipfile.ZipFile(SRC) as zin, zipfile.ZipFile(tmp, "w", zipfile.ZIP_DEFLATED) as zout:
    for item in zin.infolist():
        n = item.filename
        if n.startswith("Report/definition/pages/"):
            continue                                   # replaced below
        data = zin.read(n)
        zout.writestr(item, data, compress_type=item.compress_type)
    base = "Report/definition/pages/"
    zout.writestr(base + "pages.json", json.dumps(pages_json))
    for pname, pj, visuals in [(P1, page1_json, page1), (P2, page2_json, page2)]:
        zout.writestr(f"{base}{pname}/page.json", json.dumps(pj))
        for v in visuals:
            zout.writestr(f"{base}{pname}/visuals/{v['name']}/visual.json", json.dumps(v))
shutil.move(tmp, OUT)
print(f"{OUT}: page 1 {len(page1)} visuals, page 2 {len(page2)} visuals")
