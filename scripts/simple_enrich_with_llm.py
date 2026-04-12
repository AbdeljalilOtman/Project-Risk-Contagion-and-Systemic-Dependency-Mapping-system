"""
Simple LLM-based Graph Enrichment

This script calls Ollama gemma to extract relationships and adds them to the graph.
Preserves all original data (35 nodes, 35 edges).
"""

import json
import logging
from pathlib import Path
import requests
import time

logging.basicConfig(level=logging.INFO, format='%(asctime)s | %(levelname)s | %(message)s')
logger = logging.getLogger(__name__)


def call_ollama(prompt: str, model: str = "gemma4") -> str:
    """Call Ollama model."""
    try:
        payload = {
            "model": model,
            "prompt": prompt,
            "stream": False,
            "num_predict": 400
        }
        response = requests.post("http://localhost:11434/api/generate", json=payload, timeout=30)
        if response.status_code == 200:
            return response.json().get('response', '').strip()
        return ""
    except Exception as e:
        logger.error(f"Ollama error: {e}")
        return ""


def enrich_graph():
    """Enrich graph with LLM extractions."""
    logger.info("=" * 60)
    logger.info("🚀 LLM GRAPH ENRICHMENT")
    logger.info("=" * 60)
    
    # Load graph
    with open('data/local_graph_store.json', 'r') as f:
        graph = json.load(f)
    
    nodes_dict = graph['nodes']
    edges_list = graph['edges']
    original_edge_count = len(edges_list) if isinstance(edges_list, list) else len(edges_list)
    
    # Convert nodes dict to list if needed
    nodes = list(nodes_dict.values()) if isinstance(nodes_dict, dict) else nodes_dict
    
    logger.info(f"✅ Loaded graph: {len(nodes)} nodes, {original_edge_count} edges\n")
    
    # Build node list for LLM
    companies = [n.get('name', '') for n in nodes if n.get('label') == 'Company']
    institutions = [n.get('name', '') for n in nodes if n.get('label') == 'Institution']
    sectors = [n.get('name', '') for n in nodes if n.get('label') == 'Sector']
    
    logger.info(f"📊 Entity Summary:")
    logger.info(f"   Companies: {len(companies)}")
    logger.info(f"   Institutions: {len(institutions)}")
    logger.info(f"   Sectors: {len(sectors)}\n")
    
    new_edges = []
    
    # ===== ANALYSIS 1: Company Relationships =====
    logger.info("🔍 Analysis 1: Company Relationships")
    prompt1 = f"""Given these companies: {', '.join(companies[:10])}

Which companies COMPETE in similar markets or have similar technology?
Which have similar RISK/VOLATILITY profiles?

Format response as:
COMPETES: Company1 <-> Company2
SIMILAR_RISK: Company A <-> Company B (both volatile)

Be specific and realistic. Only list obvious relationships."""
    
    response1 = call_ollama(prompt1)
    if response1:
        logger.info("LLM Response:")
        for line in response1.split('\n'):
            if line.strip():
                logger.info(f"  {line}")
                # Parse and add edges
                if 'COMPETES:' in line:
                    parts = line.split('COMPETES:')[1].replace('<->', '|').split('|')
                    if len(parts) == 2:
                        src, tgt = parts[0].strip(), parts[1].strip()
                        if src in companies and tgt in companies:
                            new_edges.append({
                                "source": src,
                                "target": tgt,
                                "relationship": "COMPETES_WITH",
                                "properties": {"weight": 1.0, "from_llm": True}
                            })
                            logger.info(f"  ✅ Added: {src} --[COMPETES_WITH]--> {tgt}")
    time.sleep(1)
    
    # ===== ANALYSIS 2: Institutional Strategies =====
    logger.info("\n🏛️  Analysis 2: Institutional Investment Patterns")
    prompt2 = f"""Given these institutions: {', '.join(institutions)}

And these companies they might invest in: {', '.join(companies[:8])}

Which institutions likely have CONVERGING strategies?
Which institutions share the SAME RISK EXPOSURE?

Format:
CONVERGENT: Institution A & Institution B (both focus on growth/value)
SHARED_RISK: Institution A & Institution B (both exposed to crypto/semiconductor risk)

Be realistic based on fund types."""
    
    response2 = call_ollama(prompt2)
    if response2:
        logger.info("LLM Response:")
        for line in response2.split('\n'):
            if line.strip():
                logger.info(f"  {line}")
                if 'CONVERGENT:' in line or 'SHARED_RISK:' in line:
                    # Parse institutional relationships
                    parts = line.split(':', 1)[1].split('&')
                    if len(parts) == 2:
                        inst1 = parts[0].strip().split('(')[0].strip()
                        inst2 = parts[1].split('(')[0].strip()
                        if inst1 in institutions and inst2 in institutions:
                            rel_type = "CONVERGENT_STRATEGY" if 'CONVERGENT' in line else "SHARED_RISK"
                            new_edges.append({
                                "source": inst1,
                                "target": inst2,
                                "relationship": rel_type,
                                "properties": {"weight": 0.7, "from_llm": True}
                            })
                            logger.info(f"  ✅ Added: {inst1} --[{rel_type}]--> {inst2}")
    time.sleep(1)
    
    # ===== ANALYSIS 3: Sector Dynamics =====
    logger.info("\n📈 Analysis 3: Sector Interdependencies")
    prompt3 = f"""Given sectors: {', '.join(sectors)}

How do these sectors INFLUENCE each other economically?
- Does semiconductor demand affect energy prices?
- Do banking conditions affect real estate?
- Does crypto success depend on semiconductors?

Format:
INFLUENCES: SectorA influences SectorB (positive/negative, explain briefly)

Be concise and realistic."""
    
    response3 = call_ollama(prompt3)
    if response3:
        logger.info("LLM Response:")
        for line in response3.split('\n'):
            if line.strip():
                logger.info(f"  {line}")
                if 'INFLUENCES:' in line:
                    parts = line.split('influences')
                    if len(parts) == 2:
                        src = parts[0].replace('INFLUENCES:', '').strip()
                        tgt = parts[1].split('(')[0].strip()
                        if src in sectors and tgt in sectors:
                            new_edges.append({
                                "source": src,
                                "target": tgt,
                                "relationship": "SECTOR_INFLUENCE",
                                "properties": {"weight": 0.65, "from_llm": True}
                            })
                            logger.info(f"  ✅ Added: {src} --[SECTOR_INFLUENCE]--> {tgt}")
    
    # ===== Save Results =====
    logger.info(f"\n✅ Extracted {len(new_edges)} new relationships\n")
    
    # Add to graph - handle both dict and list formats for edges
    if isinstance(edges_list, list):
        graph['edges'].extend(new_edges)
    else:
        for edge in new_edges:
            key = f"{edge['source']}_{edge['target']}_{edge['relationship']}"
            graph['edges'][key] = edge
    
    with open('data/local_graph_store.json', 'w') as f:
        json.dump(graph, f, indent=2)
    
    final_edge_count = len(graph['edges']) if isinstance(graph['edges'], list) else len(graph['edges'])
    
    logger.info("=" * 60)
    logger.info("✨ ENRICHMENT COMPLETE")
    logger.info("=" * 60)
    logger.info(f"Original edges: {original_edge_count}")
    logger.info(f"New edges added: {len(new_edges)}")
    logger.info(f"Total edges now: {final_edge_count}")
    logger.info(f"\nGraph saved to: data/local_graph_store.json")
    
    # Save report
    report = {
        "original_nodes": len(nodes),
        "original_edges": original_edge_count,
        "new_edges": len(new_edges),
        "total_edges": len(graph['edges']),
        "edge_breakdown": {
            "COMPETES_WITH": len([e for e in new_edges if e['relationship'] == 'COMPETES_WITH']),
            "CONVERGENT_STRATEGY": len([e for e in new_edges if e['relationship'] == 'CONVERGENT_STRATEGY']),
            "SHARED_RISK": len([e for e in new_edges if e['relationship'] == 'SHARED_RISK']),
            "SECTOR_INFLUENCE": len([e for e in new_edges if e['relationship'] == 'SECTOR_INFLUENCE']),
        },
        "llm_responses": {
            "company_analysis": response1[:200] if response1 else "",
            "institutional_analysis": response2[:200] if response2 else "",
            "sector_analysis": response3[:200] if response3 else "",
        }
    }
    
    with open('data/enrichment_report.json', 'w') as f:
        json.dump(report, f, indent=2)
    
    logger.info(f"Report saved to: data/enrichment_report.json")


if __name__ == "__main__":
    enrich_graph()
