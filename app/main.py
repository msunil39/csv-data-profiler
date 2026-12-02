from fastapi import FastAPI, File, UploadFile, HTTPException, Query
from fastapi.responses import PlainTextResponse
from app.loader import load_csv
from app.profiler import profile
from app.reporter import generate_markdown
import logging

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

app = FastAPI(
    title="CSV Data Profiler & Quality Checker",
    description=(
        "Upload any CSV file and get a full data quality report — "
        "null rates, duplicates, outliers, cardinality, type analysis, "
        "quality score and actionable issue detection."
    ),
    version="1.0.0",
)


@app.get("/", tags=["Health"])
def root():
    return {"status": "ok", "message": "CSV Data Profiler API is running"}


@app.post("/profile", tags=["Profiler"])
async def profile_csv(file: UploadFile = File(..., description="CSV file to profile")):

    if not file.filename.endswith(".csv"):
        raise HTTPException(status_code=400, detail="Only CSV files are supported")

    file_bytes = await file.read()
    if not file_bytes:
        raise HTTPException(status_code=400, detail="Uploaded file is empty")

    try:
        df = load_csv(file_bytes, filename=file.filename)
    except ValueError as e:
        raise HTTPException(status_code=422, detail=str(e))

    report = profile(df, filename=file.filename)
    return report


@app.post("/profile/summary", tags=["Profiler"])
async def profile_summary(file: UploadFile = File(...)):

    if not file.filename.endswith(".csv"):
        raise HTTPException(status_code=400, detail="Only CSV files are supported")

    file_bytes = await file.read()
    try:
        df = load_csv(file_bytes, filename=file.filename)
    except ValueError as e:
        raise HTTPException(status_code=422, detail=str(e))

    report = profile(df, filename=file.filename)
    return {
        "filename":      report["filename"],
        "profiled_at":   report["profiled_at"],
        "summary":       report["summary"],
        "issues":        report["issues"],
        "column_names":  report["column_names"],
    }


@app.post("/profile/report", tags=["Profiler"], response_class=PlainTextResponse)
async def profile_markdown_report(file: UploadFile = File(...)):

    if not file.filename.endswith(".csv"):
        raise HTTPException(status_code=400, detail="Only CSV files are supported")

    file_bytes = await file.read()
    try:
        df = load_csv(file_bytes, filename=file.filename)
    except ValueError as e:
        raise HTTPException(status_code=422, detail=str(e))

    report  = profile(df, filename=file.filename)
    md_text = generate_markdown(report)
    return PlainTextResponse(content=md_text, media_type="text/markdown")


@app.post("/profile/issues", tags=["Profiler"])
async def profile_issues_only(file: UploadFile = File(...)):

    if not file.filename.endswith(".csv"):
        raise HTTPException(status_code=400, detail="Only CSV files are supported")

    file_bytes = await file.read()
    try:
        df = load_csv(file_bytes, filename=file.filename)
    except ValueError as e:
        raise HTTPException(status_code=422, detail=str(e))

    report = profile(df, filename=file.filename)
    return {
        "filename":      report["filename"],
        "quality_score": report["summary"]["quality_score"],
        "quality_label": report["summary"]["quality_label"],
        "total_issues":  sum(len(v) for v in report["issues"].values()),
        "issues":        report["issues"],
    }
