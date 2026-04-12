"""
Graph Enrichment with LLM-Extracted Relationships

This script uses Ollama gemma to analyze existing graph nodes and extract
implied relationships, enriching the knowledge graph without removing 
original data. It preserves all 35 original nodes and 35 edges, and adds
new relationships based on LLM analysis.

Process:
1. Load existing graph (35 nodes, 35 edges)
2. Use Ollama gemma to analyze company/institution relationships
3. Extract new relationship types:
   - INFLUENCES: One entity influences another
   - COMPETES_WITH: Companies in similar sectors
   - RISK_CORRELATED: Entities with related risk profiles
   - SECTOR_SENSITIVE: Company sensitivity to sector trends
4. Add edges to graph (preserving original data)
5. Save enriched graph
"""

import json
import logging
from pathlib import Path
from typing import Dict, List, Any, Tuple
import requests
import time
from difflib import SequenceMatcher

# Setup logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s | %(levelname)s | %(message)s'
)
logger = logging.getLogger(__name__)


class OllamaGraphEnricher:
    """Enriches knowledge graph with LLM-extracted relationships."""
    
    def __init__(self, graph_path: str = "data/local_graph_store.json", 
                 ollama_url: str = "http://localhost:11434/api/generate"):
        """
        Initialize the enricher.
        
        Args:
            graph_path: Path to existing graph store
            ollama_url: Ollama API endpoint
        """
        self.graph_path = Path(graph_path)
        self.ollama_url = ollama_url
        self.graph = None
        self.nodes_by_type = {}
        self.nodes_lookup = {}  # Build lookup table for fuzzy matching
        self.original_edges_count = 0
        self.new_edges = []
        self.enrichment_results = []
        self.skipped_edges = []  # Track skipped edges for debugging
        
    def load_graph(self) -> bool:
        """Load existing graph from JSON."""
        try:
            with open(self.graph_path, 'r') as f:
                self.graph = json.load(f)
            
            # Index nodes by type - handle both dict and list formats
            nodes = self.graph.get('nodes', {})
            if isinstance(nodes, dict):
                nodes_list = list(nodes.values())
            else:
                nodes_list = nodes
            
            for node in nodes_list:
                node_type = node.get('label', 'Unknown')
                if node_type not in self.nodes_by_type:
                    self.nodes_by_type[node_type] = []
                self.nodes_by_type[node_type].append(node)
                
                # Build lookup table with multiple keys for better matching
                node_key = node.get('key', '')
                node_name = node.get('name', '')
                node_id = node.get('id', '')
                
                # Add all possible identifiers to lookup
                for identifier in [node_key, node_name, node_id]:
                    if identifier:
                        self.nodes_lookup[identifier.lower()] = node
                        self.nodes_lookup[identifier.upper()] = node
            
            self.original_edges_count = len(self.graph.get('edges', {}))
            logger.info(f"✅ Loaded graph: {len(nodes_list)} nodes, {self.original_edges_count} edges")
            return True
        except Exception as e:
            logger.error(f"❌ Failed to load graph: {e}")
            import traceback
            traceback.print_exc()
            return False
    
    def call_ollama(self, prompt: str, max_tokens: int = 500) -> str:
        """
        Call Ollama gemma model.
        
        Args:
            prompt: Prompt to send to model
            max_tokens: Max tokens in response
            
        Returns:
            Model response text
        """
        try:
            payload = {
                "model": "gemma4",
                "prompt": prompt,
                "stream": False,
                "num_predict": max_tokens
            }
            
            response = requests.post(self.ollama_url, json=payload, timeout=30)
            if response.status_code == 200:
                return response.json().get('response', '').strip()
            else:
                logger.error(f"Ollama error: {response.status_code}")
                return ""
        except Exception as e:
            logger.error(f"Failed to call Ollama: {e}")
            return ""
    
    def extract_company_relationships(self) -> None:
        """Use LLM to extract relationships between companies."""
        logger.info("\n🔍 Analyzing company-to-company relationships...")
        
        companies = self.nodes_by_type.get('Company', [])
        if not companies:
            logger.warning("No companies found in graph")
            return
        
        company_names = [c.get('name') or c.get('key') for c in companies[:15]]  # Analyze top 15
        company_names = [n for n in company_names if n]  # Filter out None values
        
        prompt = f"""Given these technology, energy, real estate, and fintech companies: {', '.join(company_names)}

Identify:
1. Companies that compete in similar markets (COMPETES_WITH)
2. Companies with similar volatility/risk profiles (RISK_CORRELATED)
3. Companies that are positively/negatively correlated economically

Format response as:
COMPETES: Company A <-> Company B
CORRELATED_RISK: Company A <-> Company B (correlation: 0.X)
ECONOMIC: Company A influences Company B (direction)

Be specific and economic-focused."""
        
        response = self.call_ollama(prompt)
        if response:
            logger.info("📊 LLM Response (Companies):")
            logger.info(response)
            self._parse_relationships(response, "company")
            self.enrichment_results.append({"type": "company_relationships", "response": response})
    
    def extract_institution_strategies(self) -> None:
        """Use LLM to analyze institutional investment strategies."""
        logger.info("\n🏛️  Analyzing institutional investment strategies...")
        
        institutions = self.nodes_by_type.get('Institution', [])
        company_nodes = self.nodes_by_type.get('Company', [])
        
        if not institutions or not company_nodes:
            return
        
        institution_names = [i.get('name') or i.get('key') for i in institutions[:5]]
        institution_names = [n for n in institution_names if n]  # Filter None values
        company_names = [c.get('name') or c.get('key') for c in company_nodes[:8]]
        company_names = [n for n in company_names if n]  # Filter None values
        
        prompt = f"""As a financial analyst, analyze these institutional investors: {', '.join(institution_names)}

And these holdings: {', '.join(company_names)}

Determine:
1. Which institutions have converging investment thesis (similar holdings)
2. Which could face simultaneous losses (correlated exposure)
3. Dominant sector preferences for each institution
4. Risk concentration patterns

Format as:
CONVERGENT: Institution A & Institution B (common thesis: X)
SIMULTANEOUS_RISK: Institution A & Institution B (shared exposure: X)
SECTOR_FOCUS: Institution X focuses on [sector] with [volatility level]
CONCENTRATION: Institution X has [%] in [sector]

Be precise about sector names."""
        
        response = self.call_ollama(prompt)
        if response:
            logger.info("📊 LLM Response (Institutions):")
            logger.info(response)
            self._parse_relationships(response, "institution")
            self.enrichment_results.append({"type": "institution_strategies", "response": response})
    
    def extract_sector_dynamics(self) -> None:
        """Use LLM to analyze sector dynamics and sensitivities."""
        logger.info("\n📈 Analyzing sector dynamics...")
        
        sectors = self.nodes_by_type.get('Sector', [])
        companies = self.nodes_by_type.get('Company', [])
        risk_factors = self.nodes_by_type.get('RiskFactor', [])
        
        if not sectors or not companies or not risk_factors:
            return
        
        sector_names = [s.get('name') or s.get('key') for s in sectors]
        sector_names = [n for n in sector_names if n]  # Filter None values
        company_names = [c.get('name') or c.get('key') for c in companies[:12]]
        company_names = [n for n in company_names if n]  # Filter None values
        risk_names = [r.get('name') or r.get('key') for r in risk_factors]
        risk_names = [n for n in risk_names if n]  # Filter None values
        
        prompt = f"""Analyze economic relationships between these sectors: {', '.join(sector_names)}

Companies: {', '.join(company_names)}
Macro risks: {', '.join(risk_names)}

Determine:
1. Sector interdependencies (which sectors influence others)
2. Company sensitivity to each macro risk factor
3. Sectors that benefit from inflation/rising rates vs those harmed
4. Cross-sector contagion scenarios

Format as:
SECTOR_INFLUENCE: [Sector A] influences [Sector B] (strength: high/medium/low)
RISK_SENSITIVE: [Company] is highly sensitive to [Risk Factor]
RATE_IMPACT: [Sector] (benefits/harmed) from rising rates
CONTAGION: [Sector A] shock → [Sector B] impact (pathway: X)

Consider real economic relationships."""
        
        response = self.call_ollama(prompt)
        if response:
            logger.info("📊 LLM Response (Sectors):")
            logger.info(response)
            self._parse_relationships(response, "sector")
            self.enrichment_results.append({"type": "sector_dynamics", "response": response})
    
    def extract_company_correlations_by_sector(self) -> None:
        """Create correlation edges between companies in the same sector (heuristic)."""
        logger.info("\n🔗 Creating correlation edges between companies in same sector...")
        
        companies = self.nodes_by_type.get('Company', [])
        if not companies:
            return
        
        # Group companies by sector
        sector_to_companies = {}
        for company in companies:
            sector = company.get('sector', 'Unknown')
            if sector not in sector_to_companies:
                sector_to_companies[sector] = []
            sector_to_companies[sector].append(company)
        
        # Create edges between companies in the same sector
        edges_added = 0
        for sector, sector_companies in sector_to_companies.items():
            if len(sector_companies) < 2:
                continue
            
            # Connect each company with others in same sector (heuristic: they're correlated)
            for i, comp1 in enumerate(sector_companies):
                for comp2 in sector_companies[i+1:]:
                    comp1_key = comp1.get('key') or comp1.get('name')
                    comp2_key = comp2.get('key') or comp2.get('name')
                    comp1_name = comp1.get('name') or comp1.get('key')
                    comp2_name = comp2.get('name') or comp2.get('key')
                    
                    # Add bidirectional correlation (they're in same sector)
                    for src, dst in [(comp1_key, comp2_key), (comp2_key, comp1_key)]:
                        self._add_edge(src, dst, "RISK_CORRELATED", 0.65)
                        edges_added += 1
        
        logger.info(f"  Added {edges_added} sector-based correlation edges")
    
    def extract_sector_dynamics(self) -> None:
        """Use LLM to analyze sector dynamics and sensitivities."""
        logger.info("\n📈 Analyzing sector dynamics...")
        
        sectors = self.nodes_by_type.get('Sector', [])
        companies = self.nodes_by_type.get('Company', [])
        risk_factors = self.nodes_by_type.get('RiskFactor', [])
        
        if not sectors or not companies or not risk_factors:
            return
        
        sector_names = [s.get('name') or s.get('key') for s in sectors]
        sector_names = [n for n in sector_names if n]  # Filter None values
        company_names = [c.get('name') or c.get('key') for c in companies[:12]]
        company_names = [n for n in company_names if n]  # Filter None values
        risk_names = [r.get('name') or r.get('key') for r in risk_factors]
        risk_names = [n for n in risk_names if n]  # Filter None values
        
        prompt = f"""Analyze economic relationships between these sectors: {', '.join(sector_names)}

Companies: {', '.join(company_names)}
Macro risks: {', '.join(risk_names)}

Determine:
1. Sector interdependencies (which sectors influence others)
2. Company sensitivity to each macro risk factor
3. Sectors that benefit from inflation/rising rates vs those harmed
4. Cross-sector contagion scenarios

Format as:
SECTOR_INFLUENCE: [Sector A] influences [Sector B] (strength: high/medium/low)
RISK_SENSITIVE: [Company] is highly sensitive to [Risk Factor]
RATE_IMPACT: [Sector] (benefits/harmed) from rising rates
CONTAGION: [Sector A] shock → [Sector B] impact (pathway: X)

Consider real economic relationships."""
        
        response = self.call_ollama(prompt)
        if response:
            logger.info("📊 LLM Response (Sectors):")
            logger.info(response)
            self._parse_relationships(response, "sector")
            self.enrichment_results.append({"type": "sector_dynamics", "response": response})
    
    def _parse_relationships(self, response: str, relationship_type: str) -> None:
        """
        Parse LLM response and extract relationships.
        
        Args:
            response: LLM response text
            relationship_type: Type of relationships being parsed
        """
        lines = response.split('\n')
        
        for line in lines:
            line = line.strip()
            if not line:
                continue
            
            # Parse different relationship formats
            if 'COMPETES:' in line:
                self._extract_competes_relationship(line)
            elif 'CORRELATED_RISK:' in line:
                self._extract_correlated_risk(line)
            elif 'CONVERGENT:' in line:
                self._extract_convergent_strategy(line)
            elif 'SIMULTANEOUS_RISK:' in line:
                self._extract_simultaneous_risk(line)
            elif 'SECTOR_INFLUENCE:' in line:
                self._extract_sector_influence(line)
            elif 'RISK_SENSITIVE:' in line:
                self._extract_risk_sensitivity(line)
            elif 'CONTAGION:' in line:
                self._extract_contagion_path(line)
    
    def _extract_competes_relationship(self, line: str) -> None:
        """Extract COMPETES_WITH relationships."""
        try:
            # Format: "COMPETES: Company A <-> Company B"
            parts = line.replace('COMPETES:', '').strip().split('<->')
            if len(parts) == 2:
                source, target = parts[0].strip(), parts[1].strip()
                self._add_edge(source, target, "COMPETES_WITH")
        except Exception as e:
            logger.debug(f"Failed to parse competes: {e}")
    
    def _extract_correlated_risk(self, line: str) -> None:
        """Extract RISK_CORRELATED relationships."""
        try:
            # Format: "CORRELATED_RISK: Company A <-> Company B (correlation: 0.X)"
            parts = line.replace('CORRELATED_RISK:', '').split('(correlation:')[0].strip().split('<->')
            if len(parts) == 2:
                source, target = parts[0].strip(), parts[1].strip()
                weight = 0.7  # Default correlation weight
                self._add_edge(source, target, "RISK_CORRELATED", weight)
        except Exception as e:
            logger.debug(f"Failed to parse correlated risk: {e}")
    
    def _extract_convergent_strategy(self, line: str) -> None:
        """Extract CONVERGENT_STRATEGY relationships."""
        try:
            # Format: "CONVERGENT: Institution A & Institution B (common thesis: X)"
            parts = line.replace('CONVERGENT:', '').split('(common thesis:')[0].strip().split('&')
            if len(parts) == 2:
                source, target = parts[0].strip(), parts[1].strip()
                self._add_edge(source, target, "CONVERGENT_STRATEGY", 0.75)
        except Exception as e:
            logger.debug(f"Failed to parse convergent strategy: {e}")
    
    def _extract_simultaneous_risk(self, line: str) -> None:
        """Extract SIMULTANEOUS_RISK relationships."""
        try:
            # Format: "SIMULTANEOUS_RISK: Institution A & Institution B (shared exposure: X)"
            parts = line.replace('SIMULTANEOUS_RISK:', '').split('(shared exposure:')[0].strip().split('&')
            if len(parts) == 2:
                source, target = parts[0].strip(), parts[1].strip()
                self._add_edge(source, target, "SIMULTANEOUS_RISK", 0.8)
        except Exception as e:
            logger.debug(f"Failed to parse simultaneous risk: {e}")
    
    def _extract_sector_influence(self, line: str) -> None:
        """Extract SECTOR_INFLUENCE relationships."""
        try:
            # Format: "SECTOR_INFLUENCE: [Sector A] influences [Sector B] (strength: X)"
            if 'influences' in line:
                parts = line.split('influences')
                if len(parts) == 2:
                    source = parts[0].replace('SECTOR_INFLUENCE:', '').replace('[', '').replace(']', '').strip()
                    target = parts[1].split('(')[0].replace('[', '').replace(']', '').strip()
                    weight = 0.65
                    self._add_edge(source, target, "SECTOR_INFLUENCE", weight)
        except Exception as e:
            logger.debug(f"Failed to parse sector influence: {e}")
    
    def _extract_risk_sensitivity(self, line: str) -> None:
        """Extract RISK_SENSITIVE relationships."""
        try:
            # Format: "RISK_SENSITIVE: [Company] is highly sensitive to [Risk Factor]"
            if 'sensitive to' in line:
                parts = line.split('sensitive to')
                if len(parts) == 2:
                    source = parts[0].replace('RISK_SENSITIVE:', '').replace('[', '').replace(']', '').strip()
                    target = parts[1].replace('[', '').replace(']', '').strip()
                    self._add_edge(source, target, "RISK_SENSITIVE", 0.8)
        except Exception as e:
            logger.debug(f"Failed to parse risk sensitivity: {e}")
    
    def _extract_contagion_path(self, line: str) -> None:
        """Extract CONTAGION_PATH relationships."""
        try:
            # Format: "CONTAGION: [Sector A] shock → [Sector B] impact (pathway: X)"
            if '→' in line or '->' in line:
                arrow = '→' if '→' in line else '->'
                parts = line.replace('CONTAGION:', '').split(arrow)
                if len(parts) == 2:
                    source = parts[0].replace('[', '').replace(']', '').replace('shock', '').strip()
                    target = parts[1].split('(')[0].replace('[', '').replace(']', '').replace('impact', '').strip()
                    self._add_edge(source, target, "CONTAGION_PATH", 0.7)
        except Exception as e:
            logger.debug(f"Failed to parse contagion path: {e}")
    
    def _find_node_by_name(self, name: str) -> Dict[str, Any] | None:
        """
        Find node by name using fuzzy matching.
        
        Args:
            name: Node name to find
            
        Returns:
            Node dict or None if not found
        """
        name = name.strip()
        name_lower = name.lower()
        
        # Try exact match first (case-insensitive)
        if name_lower in self.nodes_lookup:
            return self.nodes_lookup[name_lower]
        
        # Try fuzzy matching
        nodes = self.graph.get('nodes', {})
        nodes_list = list(nodes.values()) if isinstance(nodes, dict) else nodes
        
        best_match = None
        best_score = 0.0
        
        for node in nodes_list:
            node_name = node.get('name', '').lower()
            node_key = node.get('key', '').lower()
            
            # Check name match
            name_score = SequenceMatcher(None, name_lower, node_name).ratio()
            key_score = SequenceMatcher(None, name_lower, node_key).ratio()
            
            max_score = max(name_score, key_score)
            if max_score > best_score and max_score >= 0.6:  # 60% threshold
                best_score = max_score
                best_match = node
        
        return best_match
    
    def _add_edge(self, source: str, target: str, relationship: str, weight: float = 1.0) -> None:
        """
        Add edge to graph if nodes exist.
        
        Args:
            source: Source node name/key
            target: Target node name/key
            relationship: Relationship type
            weight: Edge weight
        """
        # Clean node names
        source = source.strip()
        target = target.strip()
        
        # Find nodes using fuzzy matching
        source_node = self._find_node_by_name(source)
        target_node = self._find_node_by_name(target)
        
        if not source_node or not target_node:
            skip_msg = f"Skipping edge '{source}' -> '{target}': "
            if not source_node:
                skip_msg += f"source not found"
            if not target_node:
                skip_msg += f"target not found"
            logger.debug(skip_msg)
            self.skipped_edges.append({
                "source": source,
                "target": target,
                "relationship": relationship,
                "reason": skip_msg
            })
            return
        
        source_key = source_node.get('key', source_node.get('name', source))
        target_key = target_node.get('key', target_node.get('name', target))
        
        # Check for duplicates using node keys
        edges = self.graph.get('edges', {})
        if isinstance(edges, dict):
            edges_list = list(edges.values())
        else:
            edges_list = edges
        
        existing = any(
            (e.get('src') == source_key or e.get('source') == source_key) and
            (e.get('dst') == target_key or e.get('target') == target_key) and
            (e.get('rel_type') == relationship or e.get('relationship') == relationship)
            for e in edges_list
        )
        
        if existing:
            logger.debug(f"Skipping duplicate edge: {source_key} -> {target_key} ({relationship})")
            return
        
        new_edge = {
            "src": source_key,
            "dst": target_key,
            "rel_type": relationship,
            "weight": weight,
            "extracted_by_llm": True,
            "extraction_time": time.time()
        }
        
        self.new_edges.append(new_edge)
        logger.info(f"✅ Added edge: {source_key} --[{relationship}]--> {target_key}")

    
    def save_enriched_graph(self) -> bool:
        """Save enriched graph with new edges."""
        try:
            # Add new edges to graph (edges should be a list)
            if 'edges' not in self.graph:
                self.graph['edges'] = []
            
            edges = self.graph.get('edges', [])
            if isinstance(edges, list):
                self.graph['edges'].extend(self.new_edges)
            else:
                # Convert dict to list if needed
                edges_list = list(edges.values()) if isinstance(edges, dict) else []
                edges_list.extend(self.new_edges)
                self.graph['edges'] = edges_list
            
            # Save to file
            with open(self.graph_path, 'w') as f:
                json.dump(self.graph, f, indent=2)
            
            nodes = self.graph.get('nodes', {})
            if isinstance(nodes, dict):
                node_count = len(nodes)
            else:
                node_count = len(nodes)
            
            edges = self.graph.get('edges', {})
            if isinstance(edges, dict):
                edge_count = len(edges)
            else:
                edge_count = len(edges)
            
            logger.info(f"\n✅ Graph saved successfully")
            logger.info(f"   Original edges: {self.original_edges_count}")
            logger.info(f"   New edges added: {len(self.new_edges)}")
            logger.info(f"   Total edges: {edge_count}")
            
            return True
        except Exception as e:
            logger.error(f"❌ Failed to save graph: {e}")
            import traceback
            traceback.print_exc()
            return False
    
    def save_enrichment_report(self) -> None:
        """Save detailed enrichment report."""
        try:
            report = {
                "timestamp": time.time(),
                "original_stats": {
                    "nodes": len([n for n in self.graph.get('nodes', [])]),
                    "edges": self.original_edges_count
                },
                "enrichment_stats": {
                    "new_edges": len(self.new_edges),
                    "total_edges": len(self.graph.get('edges', []))
                },
                "new_edges_breakdown": {
                "COMPETES_WITH": len([e for e in self.new_edges if e.get('rel_type') == 'COMPETES_WITH']),
                "RISK_CORRELATED": len([e for e in self.new_edges if e.get('rel_type') == 'RISK_CORRELATED']),
                "CONVERGENT_STRATEGY": len([e for e in self.new_edges if e.get('rel_type') == 'CONVERGENT_STRATEGY']),
                "SIMULTANEOUS_RISK": len([e for e in self.new_edges if e.get('rel_type') == 'SIMULTANEOUS_RISK']),
                "SECTOR_INFLUENCE": len([e for e in self.new_edges if e.get('rel_type') == 'SECTOR_INFLUENCE']),
                "RISK_SENSITIVE": len([e for e in self.new_edges if e.get('rel_type') == 'RISK_SENSITIVE']),
                "CONTAGION_PATH": len([e for e in self.new_edges if e.get('rel_type') == 'CONTAGION_PATH'])
                },
                "llm_responses": self.enrichment_results
            }
            
            report_path = Path("data/enrichment_report.json")
            with open(report_path, 'w') as f:
                json.dump(report, f, indent=2)
            
            logger.info(f"📄 Enrichment report saved to {report_path}")
        except Exception as e:
            logger.error(f"Failed to save enrichment report: {e}")
    
    def enrich(self) -> bool:
        """Run complete enrichment process."""
        logger.info("=" * 60)
        logger.info("🚀 STARTING GRAPH ENRICHMENT WITH LLM")
        logger.info("=" * 60)
        
        # Load graph
        if not self.load_graph():
            return False
        
        # Extract relationships
        self.extract_company_relationships()
        time.sleep(2)  # Rate limiting
        
        self.extract_institution_strategies()
        time.sleep(2)
        
        self.extract_sector_dynamics()
        time.sleep(1)
        
        self.extract_company_correlations_by_sector()
        
        # Save enriched graph
        if not self.save_enriched_graph():
            return False
        
        # Save report
        self.save_enrichment_report()
        
        logger.info("\n" + "=" * 60)
        logger.info("✅ ENRICHMENT COMPLETE")
        logger.info("=" * 60)
        logger.info(f"Summary:")
        logger.info(f"  Original nodes: {len([n for n in self.graph.get('nodes', [])])}")
        logger.info(f"  Original edges: {self.original_edges_count}")
        logger.info(f"  NEW edges added: {len(self.new_edges)}")
        logger.info(f"  Edges skipped (not found): {len(self.skipped_edges)}")
        logger.info(f"  Total edges now: {len(self.graph.get('edges', []))}")
        logger.info("")
        
        # Log skipped edges for debugging
        if self.skipped_edges:
            logger.info("Skipped edges (node names not found):")
            for skipped in self.skipped_edges[:10]:  # Show first 10
                logger.info(f"  - {skipped['source']} -> {skipped['target']} ({skipped['reason']})")
        
        return True


def main():
    """Main execution."""
    enricher = OllamaGraphEnricher()
    enricher.enrich()


if __name__ == "__main__":
    main()
