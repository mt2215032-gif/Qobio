import io
import zipfile

import openpyxl

from tests.conftest import csv_bytes, upload


def _xlsx(rows: list[list], header: list[str]) -> bytes:
    wb = openpyxl.Workbook()
    ws = wb.active
    ws.append(header)
    for r in rows:
        ws.append(r)
    buf = io.BytesIO()
    wb.save(buf)
    return buf.getvalue()


def test_rejects_unsupported_and_disguised_files(user_client, workspace):
    ws = workspace["id"]
    cases = {
        ("malware.exe", b"MZ\x90\x00binary"): "file_type_unsupported",
        ("old.xls", b"\xd0\xcf\x11\xe0legacy"): "file_type_unsupported",
        ("fake.xlsx", b"date,total\n2024-01-01,5\n"): "file_content_mismatch",
        ("binary.csv", b"date,total\x00\x00\x01\x02"): "file_content_mismatch",
        ("empty.csv", b""): "file_empty",
        ("zip.csv", b"PK\x03\x04rest-of-zip"): "file_content_mismatch",
    }
    for (name, data), code in cases.items():
        response = upload(user_client, ws, name, data)
        assert response.status_code == 422, (name, response.text)
        assert response.json()["error"]["code"] == code, name


def test_rejects_zip_that_is_not_a_workbook_and_macro_workbooks(user_client, workspace):
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w") as zf:
        zf.writestr("hello.txt", "not excel")
    response = upload(user_client, workspace["id"], "trick.xlsx", buf.getvalue())
    assert response.json()["error"]["code"] == "file_content_mismatch"

    data = _xlsx([["2024-01-01", 5]], ["date", "total"])
    src = zipfile.ZipFile(io.BytesIO(data))
    out = io.BytesIO()
    with zipfile.ZipFile(out, "w") as zf:
        for item in src.infolist():
            zf.writestr(item, src.read(item.filename))
        zf.writestr("xl/vbaProject.bin", b"macro")
    response = upload(user_client, workspace["id"], "macro.xlsx", out.getvalue())
    assert response.json()["error"]["code"] == "file_has_macros"


def test_rejects_oversized_file(user_client, workspace, settings, monkeypatch):
    monkeypatch.setattr(settings, "max_upload_bytes", 1000)
    response = upload(user_client, workspace["id"], "big.csv", b"date,total\n" + b"2024-01-01,5\n" * 200)
    assert response.status_code == 413
    assert response.json()["error"]["code"] == "file_too_large"


def test_rejects_too_many_rows(user_client, workspace, settings, monkeypatch):
    monkeypatch.setattr(settings, "max_dataset_rows", 10)
    data = csv_bytes([[f"2024-01-{d:02d}", d] for d in range(1, 20)], ["date", "total"])
    assert upload(user_client, workspace["id"], "rows.csv", data).json()["error"]["code"] == "too_many_rows"


def test_inconsistent_csv_rows_rejected(user_client, workspace):
    data = b"date,total\n2024-01-01,5\n2024-01-02,6,extra,columns\n"
    assert upload(user_client, workspace["id"], "bad.csv", data).json()["error"]["code"] == "file_parse_failed"


def test_valid_xlsx_is_profiled_and_mapped(user_client, workspace):
    rows = [[f"2024-01-{d:02d}", "Tea", 2, 50.0] for d in range(1, 11)]
    response = upload(
        user_client,
        workspace["id"],
        "sales.xlsx",
        _xlsx(rows, ["Date", "Product", "Qty", "Unit Price"]),
        "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
    )
    assert response.status_code == 201, response.text
    body = response.json()
    assert body["file_format"] == "xlsx" and body["row_count"] == 10
    assert body["status"] == "ready"
    assert body["column_mapping"] == {"date": "Date", "product": "Product", "quantity": "Qty", "unit_price": "Unit Price"}


def test_ambiguous_columns_require_confirmation(user_client, workspace):
    data = csv_bytes([["2024-01-01", "Tea", 120, 100], ["2024-01-02", "Rice", 90, 70]], ["Day", "Item", "Amount", "Cost"])
    body = upload(user_client, workspace["id"], "ambiguous.csv", data).json()
    assert body["status"] == "needs_mapping"
    suggestion = body["quality_report"]["mapping_suggestion"]
    assert "unit_cost" in suggestion["ambiguous_roles"]
    # Analyses are blocked until the owner confirms.
    blocked = user_client.post(f"/api/v1/business/datasets/{body['id']}/analyses/overview")
    assert blocked.status_code == 409 and blocked.json()["error"]["code"] == "mapping_required"

    invalid = user_client.put(
        f"/api/v1/business/datasets/{body['id']}/mapping", json={"mapping": {"date": "Item", "revenue": "Amount"}}
    )
    assert invalid.status_code == 422
    assert invalid.json()["error"]["details"]["problems"][0]["code"] == "incompatible_type"
    ok = user_client.put(
        f"/api/v1/business/datasets/{body['id']}/mapping",
        json={"mapping": {"date": "Day", "product": "Item", "revenue": "Amount", "total_cost": "Cost"}},
    )
    assert ok.status_code == 200 and ok.json()["status"] == "ready"
    run = user_client.post(f"/api/v1/business/datasets/{body['id']}/analyses/overview").json()
    assert run["result"]["profitability"]["gross_profit"] == 40.0


def test_quality_report_flags_problems(user_client, workspace):
    rows = [[f"{d:02d}/02/2024", "Tea", str(d)] for d in range(13, 28)]
    rows += [["13/02/2024", "Tea", "13"], ["31/02/2024", "Rice", "7"], ["28/02/2024", "", "5"]]
    data = csv_bytes(rows, ["date", "product", "total"])
    body = upload(user_client, workspace["id"], "messy.csv", data).json()
    codes = {i["code"] for i in body["quality_report"]["issues"]}
    assert {"duplicate_rows", "unparseable_dates", "missing_values"} <= codes
    preview = user_client.get(f"/api/v1/business/datasets/{body['id']}/preview?limit=2").json()
    assert preview["columns"] == ["date", "product", "total"] and len(preview["rows"]) == 2


def test_arabic_windows_1256_csv(user_client, workspace):
    text = 'التاريخ,المنتج,الإجمالي\n2024-01-01,شاي,120 ج.م\n2024-01-02,أرز,"1,250.50"\n'
    body = upload(user_client, workspace["id"], "arabic.csv", text.encode("cp1256")).json()
    assert body["status"] == "ready"
    run = user_client.post(f"/api/v1/business/datasets/{body['id']}/analyses/overview").json()
    assert run["result"]["totals"]["revenue"] == 1370.5


def test_arabic_indic_digits_utf8(user_client, workspace):
    text = "التاريخ,المنتج,الإجمالي\n٢٠٢٤-٠١-٠١,شاي,١٢٠ ج.م\n٢٠٢٤-٠١-٠٢,أرز,(٢٠)\n"
    body = upload(user_client, workspace["id"], "indic.csv", text.encode("utf-8")).json()
    assert body["status"] == "ready", body
    assert "negative_values" in {i["code"] for i in body["quality_report"]["issues"]}
    run = user_client.post(f"/api/v1/business/datasets/{body['id']}/analyses/overview").json()
    # "(٢٠)" is an accounting-style negative (a return): 120 - 20.
    assert run["result"]["totals"]["revenue"] == 100.0


def test_delete_dataset_removes_file(user_client, workspace, settings):
    body = upload(user_client, workspace["id"], "x.csv", b"date,total\n2024-01-01,5\n").json()
    files = list(settings.storage_dir.rglob("*.csv"))
    assert user_client.delete(f"/api/v1/business/datasets/{body['id']}").status_code == 204
    assert not any(f.exists() for f in files if workspace["id"] in str(f))
