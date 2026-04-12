#!/usr/bin/env python3
"""
Risk Analysis Queries via FastAPI REST API

Uses the actual backend endpoints to query systemic risk on the hybrid dataset.
This is closer to how the frontend would use the API.
"""

from __future__ import annotations

import requests
import json
from typing import Any


class APIRiskAnalyzer:
    """Analyze risk using REST API endpoints."""

    def __init__(self, base_url: str = "http://127.0.0.1:8000/api"):
        self.base_url = base_url
        self.session = requests.Session()

    def get_sectors(self) -> list[dict]:
        """Fetch all sectors."""
        r = self.session.get(f"{self.base_url}/sectors")
        r.raise_for_status()
        return r.json()["sectors"]

    def query_contagion(self, question: str, max_hops: int = 3) -> dict:
        """Ask a contagion question."""
        payload = {
            "question": question,
            "max_hops": max_hops,
        }
        r = self.session.post(f"{self.base_url}/query", json=payload)
        r.raise_for_status()
        return r.json()

    def run_risk_queries(self) -> None:
        """Run example risk analysis queries."""
        print("=" * 80)
        print("RISK ANALYSIS QUERIES VIA API")
        print("=" * 80)

        # Get available sectors
        try:
            sectors = self.get_sectors()
            print(f"\n✅ Available Sectors: {len(sectors)}")
            for sector in sectors[:5]:
                print(f"   • {sector.get('name', sector.get('key'))}")
        except Exception as e:
            print(f"\n❌ Error fetching sectors: {e}")
            return

        # Query 1: Crypto crash contagion
        print("\n" + "=" * 80)
        print("QUERY 1: If Cryptocurrency sector experiences 40% decline...")
        print("=" * 80)
        q1 = "If cryptocurrency and blockchain sector experiences significant market downturn, which institutions and sectors become most vulnerable to cascading losses?"
        try:
            result = self.query_contagion(q1, max_hops=2)
            print(f"\n📊 Query Result:")
            print(f"  Status: {result.get('status', 'processing')}")
            if result.get('answer'):
                print(f"  Answer: {result['answer'][:300]}...")
            if result.get('top_institutions'):
                print(f"  ⚠️  Top At-Risk Institutions:")
                for inst in result.get('top_institutions', [])[:3]:
                    print(f"      • {inst.get('name', 'Unknown')} (Risk: {inst.get('risk_score', 0):.2f})")
            if result.get('paths'):
                print(f"  📍 Contagion Paths Found: {len(result.get('paths', []))}")
        except Exception as e:
            print(f"  ❌ Query failed: {e}")

        # Query 2: Regional bank stress scenario
        print("\n" + "=" * 80)
        print("QUERY 2: If Regional Banking sector faces deposit flight...")
        print("=" * 80)
        q2 = "If regional banks face significant deposit outflows due to interest rate environment, what second and third-order effects ripple through the financial system?"
        try:
            result = self.query_contagion(q2, max_hops=3)
            print(f"\n📊 Query Result:")
            if result.get('answer'):
                print(f"  Answer: {result['answer'][:300]}...")
            if result.get('bridge_institutions'):
                print(f"  🌉 Bridge Institutions (at risk due to indirect exposure):")
                for inst in result.get('bridge_institutions', [])[:3]:
                    print(f"      • {inst.get('name', 'Unknown')}")
            print(f"  Path Complexity: {len(result.get('paths', []))} multi-hop paths")
        except Exception as e:
            print(f"  ❌ Query failed: {e}")

        # Query 3: Semiconductor crisis
        print("\n" + "=" * 80)
        print("QUERY 3: If Semiconductor production is disrupted...")
        print("=" * 80)
        q3 = "What sectors and institutions are vulnerable if semiconductor supply chain suffers major disruption, including both direct technology exposure and interest rate implications?"
        try:
            result = self.query_contagion(q3, max_hops=2)
            print(f"\n📊 Query Result:")
            if result.get('answer'):
                print(f"  Answer: {result['answer'][:300]}...")
            print(f"  Supporting Evidence: {len(result.get('supporting_chunks', []))} chunks")
        except Exception as e:
            print(f"  ❌ Query failed: {e}")

        # Query 4: Commercial Real Estate analysis
        print("\n" + "=" * 80)
        print("QUERY 4: Which institutions are most exposed to Commercial Real Estate risk?")
        print("=" * 80)
        q4 = "Identify the institutions with the highest exposure to commercial real estate sector through both direct holdings and sector correlation risk."
        try:
            result = self.query_contagion(q4, max_hops=2)
            print(f"\n📊 Query Result:")
            if result.get('top_institutions'):
                print(f"  🏢 Most Exposed Institutions:")
                for i, inst in enumerate(result.get('top_institutions', [])[:5], 1):
                    name = inst.get('name', 'Unknown')
                    exposure = inst.get('exposure_value', 0) / 1e6
                    print(f"      {i}. {name} (~${exposure:.0f}M exposure)")
            if result.get('paths'):
                print(f"  📍 Transmission Paths: {len(result.get('paths', []))}")
        except Exception as e:
            print(f"  ❌ Query failed: {e}")

        # Query 5: Macro risk analysis
        print("\n" + "=" * 80)
        print("QUERY 5: What macro factors create systemic risk?")
        print("=" * 80)
        q5 = "Given current interest rate and inflation environment, which sectors and institutions face the highest macro-driven risk?"
        try:
            result = self.query_contagion(q5, max_hops=2)
            print(f"\n📊 Query Result:")
            if result.get('answer'):
                print(f"  Answer: {result['answer'][:400]}...")
        except Exception as e:
            print(f"  ❌ Query failed: {e}")

        print("\n" + "=" * 80)
        print("✅ Risk analysis queries complete!")
        print("=" * 80 + "\n")


def main():
    """Main entry point."""
    analyzer = APIRiskAnalyzer()
    
    # Check if API is running
    try:
        response = analyzer.session.get(f"{analyzer.base_url}/health")
        if response.status_code != 200:
            print("❌ Backend API is not responding (HTTP 200)")
            print(f"   Make sure the server is running: python -m uvicorn graphrag_finance.api.server:app")
            return 1
    except Exception as e:
        print(f"❌ Cannot connect to backend API: {e}")
        print(f"   Make sure the server is running on http://127.0.0.1:8000")
        print(f"   Start it with: python -m uvicorn graphrag_finance.api.server:app --reload")
        return 1

    analyzer.run_risk_queries()
    return 0


if __name__ == "__main__":
    exit(main())
