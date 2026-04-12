#!/usr/bin/env python3
"""
Risk Analysis Queries on the Hybrid Real Financial Dataset

Demonstrates:
1. Institution exposure by sector
2. Contagion pathways (multi-hop risk propagation)
3. Sector shock scenarios
4. Vulnerability rankings
5. Critical interconnections
"""

from __future__ import annotations

import json
from pathlib import Path
from collections import defaultdict, deque
from typing import Any


class RiskAnalyzer:
    """Analyze systemic risk in the financial network."""

    def __init__(self, graph_store_path: str = "data/local_graph_store.json"):
        """Load graph store."""
        with open(graph_store_path) as f:
            self.data = json.load(f)
        
        self.nodes = self.data.get("nodes", {})
        self.edges = self.data.get("edges", [])
        self._build_indexes()

    def _build_indexes(self) -> None:
        """Build lookup indexes for efficient querying."""
        # Index nodes by type
        self.nodes_by_type = defaultdict(dict)
        for node_key, node in self.nodes.items():
            label = node.get("label", "Unknown")
            self.nodes_by_type[label][node_key] = node

        # Index edges
        self.outgoing_edges = defaultdict(list)
        self.incoming_edges = defaultdict(list)
        for edge in self.edges:
            src = edge.get("src")
            dst = edge.get("dst")
            rel_type = edge.get("rel_type")
            self.outgoing_edges[src].append((dst, rel_type))
            self.incoming_edges[dst].append((src, rel_type))

    def analyze_all(self) -> None:
        """Run all risk analyses."""
        print("=" * 80)
        print("SYSTEMIC RISK ANALYSIS: HYBRID REAL FINANCIAL DATASET")
        print("=" * 80)

        self._analyze_institution_exposure()
        self._analyze_sector_concentration()
        self._analyze_contagion_pathways()
        self._analyze_vulnerability()
        self._analyze_critical_connections()

    def _analyze_institution_exposure(self) -> None:
        """Analyze which institutions are exposed to which sectors."""
        print("\n" + "=" * 80)
        print("1️⃣  INSTITUTIONAL EXPOSURE TO VOLATILE SECTORS")
        print("=" * 80)

        institutions = self.nodes_by_type.get("Institution", {})
        sectors = self.nodes_by_type.get("Sector", {})

        for inst_key, inst in sorted(institutions.items()):
            inst_name = inst.get("name", inst_key)
            
            # Find companies this institution holds
            holdings = defaultdict(list)
            for dst, rel_type in self.outgoing_edges.get(inst_key, []):
                if rel_type == "INVESTED_IN":
                    company = self.nodes.get(dst, {})
                    if company.get("label") == "Company":
                        sector = company.get("name", "Unknown")
                        # Try to find sector node
                        for edge in self.edges:
                            if edge.get("src") == dst and edge.get("rel_type") == "BELONGS_TO":
                                sector_key = edge.get("dst")
                                sector_node = self.nodes.get(sector_key, {})
                                sector = sector_node.get("name", sector)
                                break
                        holdings[sector].append(company)

            if holdings:
                exposure_value = sum(
                    [company.get("value_usd", 0) for companies in holdings.values() for company in companies.values()]
                )
                print(f"\n🏢 {inst_name}")
                print(f"   Total Exposure: ${exposure_value/1e6:.0f}M across {len(holdings)} sectors")
                
                for sector, companies in sorted(holdings.items()):
                    sector_exposure = sum([c.get("value_usd", 0) if isinstance(c, dict) else 0 for c in companies])
                    print(f"     • {sector}: ${sector_exposure/1e6:.0f}M")

    def _analyze_sector_concentration(self) -> None:
        """Identify which sectors have concentrated holdings."""
        print("\n" + "=" * 80)
        print("2️⃣  SECTOR CONCENTRATION & VOLATILITY")
        print("=" * 80)

        sectors = self.nodes_by_type.get("Sector", {})
        
        for sector_key, sector in sorted(sectors.items()):
            sector_name = sector.get("name", sector_key)
            
            # Find companies in this sector
            companies = []
            for company_key, company in self.nodes_by_type.get("Company", {}).items():
                if company.get("sector") == sector_name:
                    companies.append(company)
            
            if not companies:
                continue
            
            # Find institutional owners
            holders = defaultdict(float)
            for company in companies:
                for src, rel_type in self.incoming_edges.get(company.get("key"), []):
                    if rel_type == "INVESTED_IN":
                        holder = self.nodes.get(src, {})
                        if holder.get("label") == "Institution":
                            holder_name = holder.get("name", src)
                            holders[holder_name] += company.get("value_usd", 0)
            
            if holders:
                avg_volatility = sum([c.get("volatility_score", 0.5) for c in companies]) / len(companies)
                print(f"\n📊 {sector_name}")
                print(f"   {len(companies)} companies | Avg Volatility: {avg_volatility:.2f}")
                print(f"   Institutional Holders: {len(holders)}")
                
                for holder, value in sorted(holders.items(), key=lambda x: -x[1])[:3]:
                    print(f"     • {holder}: ${value/1e6:.0f}M")

    def _analyze_contagion_pathways(self) -> None:
        """Identify multi-hop contagion pathways."""
        print("\n" + "=" * 80)
        print("3️⃣  CONTAGION PATHWAYS (Multi-Hop Risk Propagation)")
        print("=" * 80)

        # Scenario: "If Crypto sector crashes, who is affected?"
        crypto_companies = [
            k for k, v in self.nodes_by_type.get("Company", {}).items()
            if v.get("sector") == "Fintech & Crypto"
        ]

        if crypto_companies:
            print(f"\n⚠️  SCENARIO: Fintech & Crypto sector defaults")
            print(f"   Affected Companies: {', '.join([self.nodes[k].get('name', k)[:10] for k in crypto_companies[:3]])}")
            
            # Find institutions holding crypto companies
            at_risk_institutions = set()
            for crypto_key in crypto_companies:
                for src, rel_type in self.incoming_edges.get(crypto_key, []):
                    if rel_type == "INVESTED_IN":
                        at_risk_institutions.add(src)
            
            print(f"\n   PRIMARY EXPOSURE (Direct holders):")
            for inst_key in at_risk_institutions:
                inst = self.nodes.get(inst_key, {})
                if inst.get("label") == "Institution":
                    inst_name = inst.get("name", inst_key)
                    print(f"     🔴 {inst_name}")

        # Scenario: "If Regional Banks crash, contagion to real estate?"
        regional_banks = [
            k for k, v in self.nodes_by_type.get("Company", {}).items()
            if "bank" in v.get("name", "").lower() or v.get("sector") == "Regional Banking"
        ]

        if regional_banks:
            print(f"\n⚠️  SCENARIO: Regional Banking sector defaults")
            print(f"   Affected Companies: {', '.join([self.nodes[k].get('name', k)[:15] for k in regional_banks[:3]])}")
            
            # Check sector correlations
            for edge in self.edges:
                if edge.get("rel_type") == "CORRELATED_WITH":
                    print(f"     ↔️  {self.nodes.get(edge.get('src'), {}).get('name', edge.get('src'))} "
                          f"({edge.get('props', {}).get('coefficient', 0.5):.2f})")
                    if edge.get('props', {}).get('coefficient', 0) > 0.7:
                        print(f"        ⚠️  HIGH CORRELATION - Secondary risk to connected sector")

    def _analyze_vulnerability(self) -> None:
        """Rank institutions by vulnerability."""
        print("\n" + "=" * 80)
        print("4️⃣  INSTITUTIONAL VULNERABILITY RANKING")
        print("=" * 80)

        institutions = self.nodes_by_type.get("Institution", {})
        vulnerability_scores = {}

        for inst_key, inst in institutions.items():
            inst_name = inst.get("name", inst_key)
            
            # Find all holdings
            holdings = []
            for dst, rel_type in self.outgoing_edges.get(inst_key, []):
                if rel_type == "INVESTED_IN":
                    company = self.nodes.get(dst, {})
                    if company.get("label") == "Company":
                        volatility = company.get("volatility_score", 0.5)
                        holdings.append(volatility)
            
            if not holdings:
                continue
            
            # Vulnerability = average volatility of holdings
            avg_volatility = sum(holdings) / len(holdings)
            num_holdings = len(holdings)
            
            # Concentration penalty
            concentration_penalty = 0
            if num_holdings < 5:
                concentration_penalty = 0.2  # Few holdings = more risk
            
            vulnerability_score = min(1.0, avg_volatility + concentration_penalty)
            vulnerability_scores[inst_name] = {
                "score": vulnerability_score,
                "holdings": num_holdings,
                "avg_volatility": avg_volatility,
            }

        # Rank by vulnerability
        print(f"\n🚨 Most Vulnerable to Market Shocks:\n")
        for i, (name, data) in enumerate(
            sorted(vulnerability_scores.items(), key=lambda x: -x[1]["score"])[:5], 1
        ):
            risk_level = "🔴 CRITICAL" if data["score"] > 0.7 else "🟠 HIGH" if data["score"] > 0.6 else "🟡 MEDIUM"
            print(f"  {i}. {name} {risk_level}")
            print(f"     Volatility Score: {data['avg_volatility']:.2f} | Holdings: {data['holdings']}")

    def _analyze_critical_connections(self) -> None:
        """Identify critical institutional interconnections."""
        print("\n" + "=" * 80)
        print("5️⃣  CRITICAL INTERCONNECTIONS")
        print("=" * 80)

        # Find companies held by multiple major institutions
        company_holders = defaultdict(list)
        institutions = self.nodes_by_type.get("Institution", {})

        for inst_key in institutions:
            for dst, rel_type in self.outgoing_edges.get(inst_key, []):
                if rel_type == "INVESTED_IN":
                    company_holders[dst].append(inst_key)

        # Find the most interconnected companies
        critical_companies = [
            (k, v) for k, v in company_holders.items()
            if len(v) >= 3
        ]
        critical_companies.sort(key=lambda x: -len(x[1]))

        if critical_companies:
            print(f"\n🔗 Companies held by MULTIPLE major institutions:\n")
            for company_key, holder_keys in critical_companies[:5]:
                company = self.nodes.get(company_key, {})
                company_name = company.get("name", company_key)
                volatility = company.get("volatility_score", 0.5)
                
                print(f"  {company_name} (Volatility: {volatility:.2f})")
                print(f"    Held by {len(holder_keys)} institutions:")
                for holder_key in holder_keys:
                    holder = self.nodes.get(holder_key, {})
                    print(f"      • {holder.get('name', holder_key)}")
                if volatility > 0.7:
                    print(f"    ⚠️  HIGH RISK: Multiple major institutions exposed to volatile asset")

    def print_summary(self) -> None:
        """Print summary statistics."""
        print("\n" + "=" * 80)
        print("SUMMARY STATISTICS")
        print("=" * 80)
        print(f"  Total Nodes: {len(self.nodes)}")
        print(f"  Total Edges: {len(self.edges)}")
        print(f"  Institutions: {len(self.nodes_by_type.get('Institution', {}))}")
        print(f"  Companies: {len(self.nodes_by_type.get('Company', {}))}")
        print(f"  Sectors: {len(self.nodes_by_type.get('Sector', {}))}")
        print(f"  Risk Factors: {len(self.nodes_by_type.get('RiskFactor', {}))}")
        print("=" * 80 + "\n")


def main():
    """Run risk analysis."""
    analyzer = RiskAnalyzer()
    analyzer.analyze_all()
    analyzer.print_summary()


if __name__ == "__main__":
    main()
