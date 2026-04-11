from __future__ import annotations

import json
import re
from typing import Any

import requests
from bs4 import BeautifulSoup

from graphrag_finance.config import get_settings
from graphrag_finance.models import FilingHolding, RiskDocument
from graphrag_finance.utils.text import normalize_whitespace, to_float


class SecEdgarClient:
    def __init__(self) -> None:
        self.settings = get_settings()
        self.session = requests.Session()
        self.session.headers.update(
            {
                "User-Agent": self.settings.sec_user_agent,
                "Accept-Encoding": "gzip, deflate",
            }
        )
        self._company_cik_index: dict[str, str] | None = None

    def _get_json(self, url: str) -> dict[str, Any]:
        response = self.session.get(url, timeout=30)
        response.raise_for_status()
        return response.json()

    def _get_text(self, url: str) -> str:
        response = self.session.get(url, timeout=30)
        response.raise_for_status()
        return response.text

    def get_submissions(self, cik: str) -> dict[str, Any]:
        padded = str(cik).strip().zfill(10)
        url = f"{self.settings.sec_base_url.rstrip('/')}/submissions/CIK{padded}.json"
        return self._get_json(url)

    @staticmethod
    def _normalize_company_lookup(name: str) -> str:
        cleaned = re.sub(r"[^a-zA-Z0-9\s]", " ", name.lower())
        cleaned = re.sub(r"\b(inc|incorporated|corp|corporation|co|company|ltd|limited|plc|llc)\b", " ", cleaned)
        cleaned = re.sub(r"\s+", " ", cleaned).strip()
        return cleaned

    def _ensure_company_cik_index(self) -> None:
        if self._company_cik_index is not None:
            return

        self._company_cik_index = {}
        try:
            url = "https://www.sec.gov/files/company_tickers.json"
            payload = self._get_json(url)
        except Exception:
            return

        for _, row in payload.items():
            title = str(row.get("title", "")).strip()
            cik = str(row.get("cik_str", "")).strip()
            if not title or not cik:
                continue
            self._company_cik_index[self._normalize_company_lookup(title)] = cik

    def resolve_company_cik(self, company_name: str) -> str:
        self._ensure_company_cik_index()
        if not self._company_cik_index:
            return ""
        key = self._normalize_company_lookup(company_name)
        return self._company_cik_index.get(key, "")

    def list_recent_filings(self, cik: str, form_prefix: str, limit: int = 1) -> list[dict[str, Any]]:
        data = self.get_submissions(cik)
        filer_name = str(data.get("name", "")).strip() or f"CIK {str(cik).zfill(10)}"
        recent = data.get("filings", {}).get("recent", {})
        forms = recent.get("form", [])
        accessions = recent.get("accessionNumber", [])
        filing_dates = recent.get("filingDate", [])
        primary_docs = recent.get("primaryDocument", [])

        output: list[dict[str, Any]] = []
        for idx, form in enumerate(forms):
            if not str(form).startswith(form_prefix):
                continue
            accession = accessions[idx]
            filing_date = filing_dates[idx]
            primary_doc = primary_docs[idx]
            output.append(
                {
                    "cik": str(cik),
                    "filer_name": filer_name,
                    "form": form,
                    "accession": accession,
                    "filing_date": filing_date,
                    "primary_document": primary_doc,
                }
            )
            if len(output) >= limit:
                break
        return output

    def _build_filing_url(self, cik: str, accession: str, primary_document: str) -> str:
        clean_cik = str(int(str(cik).strip()))
        clean_accession = accession.replace("-", "")
        return f"{self.settings.sec_archives_url.rstrip('/')}/{clean_cik}/{clean_accession}/{primary_document}"

    def _build_filing_directory(self, cik: str, accession: str) -> str:
        clean_cik = str(int(str(cik).strip()))
        clean_accession = accession.replace("-", "")
        return f"{self.settings.sec_archives_url.rstrip('/')}/{clean_cik}/{clean_accession}"

    def _discover_13f_xml_urls(self, cik: str, accession: str) -> list[str]:
        directory = self._build_filing_directory(cik, accession)
        index_url = f"{directory}/index.json"
        try:
            index_data = self._get_json(index_url)
        except Exception:
            return []

        items = index_data.get("directory", {}).get("item", [])
        urls: list[str] = []
        for item in items:
            name = str(item.get("name", ""))
            lowered = name.lower()
            if not lowered.endswith(".xml"):
                continue
            if lowered in {"primary_doc.xml"}:
                continue
            urls.append(f"{directory}/{name}")
        return urls

    def fetch_10k_risk_factors(self, cik: str, limit: int = 1) -> list[RiskDocument]:
        filings = self.list_recent_filings(cik=cik, form_prefix="10-K", limit=limit)
        output: list[RiskDocument] = []

        for filing in filings:
            url = self._build_filing_url(
                cik=filing["cik"],
                accession=filing["accession"],
                primary_document=filing["primary_document"],
            )
            text = self._get_text(url)
            risk_text = self.extract_item_1a_risk_factors(text)
            if not risk_text:
                continue

            output.append(
                RiskDocument(
                    company_cik=filing["cik"],
                    company_name=filing.get("filer_name") or f"CIK {str(filing['cik']).zfill(10)}",
                    filing_date=filing["filing_date"],
                    source_doc=url,
                    risk_text=risk_text,
                )
            )

        return output

    def fetch_13f_holdings(self, cik: str, limit: int = 1) -> list[FilingHolding]:
        filings = self.list_recent_filings(cik=cik, form_prefix="13F-HR", limit=limit)
        output: list[FilingHolding] = []

        for filing in filings:
            filing_url = self._build_filing_url(
                cik=filing["cik"],
                accession=filing["accession"],
                primary_document=filing["primary_document"],
            )
            candidate_docs = [(filing_url, self._get_text(filing_url))]
            for xml_url in self._discover_13f_xml_urls(filing["cik"], filing["accession"]):
                try:
                    candidate_docs.append((xml_url, self._get_text(xml_url)))
                except Exception:
                    continue

            for source_url, filing_text in candidate_docs:
                soup = BeautifulSoup(filing_text, "xml")
                info_tables = soup.find_all("infoTable")
                if not info_tables:
                    info_tables = soup.find_all(re.compile(r"infotable", re.IGNORECASE))

                for table in info_tables:
                    issuer_tag = table.find("nameOfIssuer") or table.find("nameofissuer")
                    value_tag = table.find("value")
                    ticker_tag = table.find("cusip")

                    issuer = issuer_tag.get_text(strip=True) if issuer_tag else "Unknown Issuer"
                    value = value_tag.get_text(strip=True) if value_tag else "0"
                    ticker = ticker_tag.get_text(strip=True) if ticker_tag else None

                    output.append(
                        FilingHolding(
                            manager_cik=str(filing["cik"]),
                            manager_name=f"Manager {str(filing['cik']).zfill(10)}",
                            company_cik=self.resolve_company_cik(issuer),
                            company_name=issuer,
                            ticker=ticker,
                            value_usd=to_float(value, default=0.0) * 1000.0,
                            filing_date=filing["filing_date"],
                            source_doc=source_url,
                        )
                    )

                if info_tables:
                    break

        return output

    @staticmethod
    def extract_item_1a_risk_factors(filing_text: str) -> str:
        # Filing formats vary heavily; extract text and find the most substantial Item 1A span.
        plain = BeautifulSoup(filing_text, "html.parser").get_text(" ")
        plain = normalize_whitespace(plain)

        start_pattern = re.compile(r"item\s*1a\.?\s*risk\s*factors\b", flags=re.IGNORECASE)
        end_pattern = re.compile(
            r"item\s*1b\.?|item\s*2\.?|item\s*ii\.?|signatures?",
            flags=re.IGNORECASE,
        )

        starts = list(start_pattern.finditer(plain))
        best = ""

        for start in starts:
            start_idx = start.end()
            end_match = end_pattern.search(plain, pos=start_idx)
            end_idx = end_match.start() if end_match else min(len(plain), start_idx + 18000)
            candidate = normalize_whitespace(plain[start_idx:end_idx])
            if len(candidate) > len(best):
                best = candidate

        if len(best) > 200:
            return best

        loose = re.search(r"risk\s*factors", plain, flags=re.IGNORECASE)
        if loose:
            start_idx = loose.end()
            return normalize_whitespace(plain[start_idx : min(len(plain), start_idx + 8000)])

        if len(plain) > 6000:
            return plain[:6000]
        return plain
