from contextlib import asynccontextmanager
from datetime import date

import pandas as pd
from fastapi import (
    FastAPI,
    File,
    HTTPException,
    UploadFile,
)

from categories import (
    load_category_rules,
)
from database import (
    delete_transaction,
    get_spending_summary,
    get_transactions,
)
from initialization import initialize_application
from models import (
    CategoryCreate,
    CategoryUpdate,
    ImportResponse,
    KeywordCreate,
    MessageResponse,
    SpendingSummaryResponse,
    TransactionResponse,
)
from services import (
    create_category,
    create_keyword,
    delete_category,
    delete_keyword,
    import_transactions,
    update_category,
)


@asynccontextmanager
async def lifespan(app: FastAPI):
    _, rules_path, db_path = initialize_application()
    app.state.rules_path = rules_path
    app.state.db_path = db_path
    yield


app = FastAPI(
    title="Bill Tracker API",
    lifespan=lifespan,
)


def validate_date_range(start_date, end_date):
    if start_date and end_date and start_date > end_date:
        raise HTTPException(
            status_code=400,
            detail="Start date cannot be after end date.",
        )


@app.get("/", tags=["General"])
def root():
    return {"message": "Bill Tracker API is running"}


@app.get("/health", tags=["General"])
def health_check():
    return {"status": "ok"}


@app.get(
    "/transactions",
    response_model=list[TransactionResponse],
    tags=["Transactions"],
)
def list_transactions(
    start_date: date | None = None,
    end_date: date | None = None,
):
    validate_date_range(start_date, end_date)

    transactions = get_transactions(
        app.state.db_path,
        start_date.isoformat() if start_date else None,
        end_date.isoformat() if end_date else None,
    )

    result = []

    for (
        transaction_id,
        transaction_date,
        description,
        amount,
        category,
    ) in transactions:
        transaction = {
            "id": transaction_id,
            "date": transaction_date,
            "description": description,
            "amount": amount,
            "category": category,
        }
        result.append(transaction)

    return result


@app.get(
    "/spending-summary",
    response_model=list[SpendingSummaryResponse],
    tags=["Reports"],
)
def list_spending_summary(
    start_date: date | None = None,
    end_date: date | None = None,
):
    validate_date_range(start_date, end_date)

    spending_summary = get_spending_summary(
        app.state.db_path,
        start_date.isoformat() if start_date else None,
        end_date.isoformat() if end_date else None,
    )

    result = []

    for category, total_amount in spending_summary:
        summary = {"category": category, "total_amount": total_amount}
        result.append(summary)

    return result


@app.get(
    "/categories",
    response_model=dict[str, list[str]],
    tags=["Categories"],
)
def list_categories():
    return load_category_rules(app.state.rules_path)


@app.post(
    "/categories",
    response_model=MessageResponse,
    status_code=201,
    tags=["Categories"],
)
def add_category(category: CategoryCreate):
    rules = load_category_rules(app.state.rules_path)

    try:
        create_category(
            rules,
            app.state.rules_path,
            category.name,
        )
    except ValueError as error:
        raise HTTPException(
            status_code=400,
            detail=str(error),
        )

    return {"message": "Category added successfully."}


@app.patch(
    "/categories/{category_name}",
    response_model=MessageResponse,
    tags=["Categories"],
)
def rename_category(category_name: str, category: CategoryUpdate):
    rules = load_category_rules(app.state.rules_path)
    try:
        update_category(
            rules,
            app.state.rules_path,
            app.state.db_path,
            category_name,
            category.name,
        )
    except ValueError as error:
        raise HTTPException(
            status_code=400,
            detail=str(error),
        )

    return {"message": "Category renamed successfully."}


@app.delete(
    "/categories/{category_name}",
    response_model=MessageResponse,
    tags=["Categories"],
)
def remove_category(category_name: str):
    rules = load_category_rules(app.state.rules_path)

    try:
        delete_category(
            rules,
            app.state.rules_path,
            app.state.db_path,
            category_name,
        )
    except ValueError as error:
        raise HTTPException(
            status_code=400,
            detail=str(error),
        )

    return {"message": "Category removed successfully."}


@app.post(
    "/categories/{category_name}/keywords",
    response_model=MessageResponse,
    status_code=201,
    tags=["Categories"],
)
def add_keyword(category_name: str, keyword: KeywordCreate):
    rules = load_category_rules(app.state.rules_path)

    try:
        create_keyword(
            rules,
            app.state.rules_path,
            app.state.db_path,
            category_name,
            keyword.name,
        )
    except ValueError as error:
        raise HTTPException(
            status_code=400,
            detail=str(error),
        )

    return {"message": "Keyword added successfully."}


@app.delete(
    "/categories/{category_name}/keywords/{keyword_name}",
    response_model=MessageResponse,
    tags=["Categories"],
)
def remove_keyword(category_name: str, keyword_name: str):
    rules = load_category_rules(app.state.rules_path)

    try:
        delete_keyword(
            rules,
            app.state.rules_path,
            app.state.db_path,
            category_name,
            keyword_name,
        )
    except ValueError as error:
        raise HTTPException(
            status_code=400,
            detail=str(error),
        )

    return {"message": "Keyword removed successfully."}


@app.delete(
    "/transactions/{transaction_id}",
    response_model=MessageResponse,
    tags=["Transactions"],
)
def remove_transaction(transaction_id: int):
    if transaction_id <= 0 or transaction_id > 2**63 - 1:
        raise HTTPException(
            status_code=400,
            detail="Invalid transaction ID.",
        )

    if not delete_transaction(app.state.db_path, transaction_id):
        raise HTTPException(
            status_code=404,
            detail="Transaction not found.",
        )

    return {"message": "Transaction removed successfully."}


@app.post(
    "/transactions/import",
    response_model=ImportResponse,
    status_code=201,
    tags=["Transactions"],
)
def upload_transactions(
    file: UploadFile = File(...),
    allow_duplicates: bool = False,
):
    if not file.filename or not file.filename.lower().endswith(".csv"):
        raise HTTPException(
            status_code=400,
            detail="Only CSV files are supported.",
        )

    rules = load_category_rules(app.state.rules_path)

    try:
        inserted_count, duplicate_count = import_transactions(
            app.state.db_path,
            file.file,
            rules,
            lambda _: allow_duplicates,
        )
    except pd.errors.ParserError as error:
        raise HTTPException(
            status_code=400,
            detail=f"Invalid CSV format: {error}",
        )
    except ValueError as error:
        raise HTTPException(
            status_code=400,
            detail=f"Import failed: {error}",
        )

    return {
        "message": "Transactions imported successfully.",
        "inserted_count": inserted_count,
        "duplicate_count": duplicate_count,
    }
