"""
Ingest Additional Data with LLM-Based Relationship Extraction

This script adds more real companies, institutions, and sectors to the graph
using LLM analysis to determine relationships, without removing existing data.

Process:
1. Load existing graph (currently 35 nodes, 35 edges)
2. Add new real companies (tech-focused, volatile)
3. Add new institutions (if unique)
4. Use LLM to analyze relationships
5. Ingest new holdings based on LLM insights
6. Preserve all original 35 nodes and 35 edges
7. Result: 45+ nodes, 45+ edges
"""

import json
import logging
from pathlib import Path
from typing import Dict, List, Any
import requests
import yfinance as yf
import time

# Setup logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s | %(levelname)s | %(message)s'
)
logger = logging.getLogger(__name__)


class AdditionalDataIngestor:
    """Ingests additional companies and relationships using LLM analysis."""
    
    # Additional volatile companies (not already in main dataset)
    ADDITIONAL_COMPANIES = {
        'TSLA': {'sector': 'Semiconductors & Tech', 'volatility': 0.65},
        'ORCL': {'sector': 'Technology', 'volatility': 0.45},
        'SNOW': {'sector': 'Technology', 'volatility': 0.72},
        'CRM': {'sector': 'Technology', 'volatility': 0.55},
        'SUI': {'sector': 'Semiconductors & Tech', 'volatility': 0.70},
        'RIOT': {'sector': 'Fintech & Crypto', 'volatility': 0.95},
        'MARA': {'sector': 'Fintech & Crypto', 'volatility': 0.92},
        'HOOD': {'sector': 'Fintech & Crypto', 'volatility': 0.82},
        'MU': {'sector': 'Semiconductors & Tech', 'volatility': 0.68},
        'ASML': {'sector': 'Semiconductors & Tech', 'volatility': 0.52},
    }
    
    # Additional institutions
    ADDITIONAL_INSTITUTIONS = {
        'Berkshire Hathaway': 'Investment Holding Company',
        'Fidelity': 'Asset Manager',
        'Charles Schwab': 'Brokerage/Custodian',
    }
    
    # Existing companies (to avoid duplicates)
    EXISTING_COMPANIES = {
        'NVDA', 'AMD', 'QCOM', 'VNO', 'PGRE', 'PNC', 'MTB', 'TFC', 'KEY',
        'COIN', 'MSTR', 'PLTR', 'SQ', 'MRO', 'VLO', 'COP', 'MMI', 'AVGO'
    }
    
    def __init__(self, graph_path: str = "data/local_graph_store.json",
                 ollama_url: str = "http://localhost:11434/api/generate"):
        """
        Initialize ingestor.
        
        Args:
            graph_path: Path to graph store
            ollama_url: Ollama API endpoint
        """
        self.graph_path = Path(graph_path)
        self.ollama_url = ollama_url
        self.graph = None
        self.new_nodes = []
        self.new_edges = []
        self.llm_insights = []
        
    def load_graph(self) -> bool:
        """Load existing graph."""
        try:
            with open(self.graph_path, 'r') as f:
                self.graph = json.load(f)
            # Count nodes correctly (handle dict format)
            nodes = self.graph.get('nodes', {})
            node_count = len(nodes.values()) if isinstance(nodes, dict) else len(nodes)
            logger.info(f"✅ Loaded graph: {node_count} nodes")
            return True
        except Exception as e:
            logger.error(f"❌ Failed to load graph: {e}")
            return False
    
    def fetch_company_data(self) -> Dict[str, Dict]:
        """Fetch real volatility data for additional companies."""
        logger.info("\n📊 Fetching real market data for additional companies...")
        
        company_data = {}
        for ticker, data in self.ADDITIONAL_COMPANIES.items():
            try:
                ticker_obj = yf.Ticker(ticker)
                hist = ticker_obj.history(period='1y')
                
                if len(hist) > 0:
                    returns = hist['Close'].pct_change()
                    volatility = returns.std()
                    market_cap = ticker_obj.info.get('marketCap', 0)
                    name = ticker_obj.info.get('longName', ticker)
                    
                    company_data[ticker] = {
                        'name': name,
                        'market_cap': market_cap,
                        'volatility': float(volatility),
                        'sector': data['sector']
                    }
                    logger.info(f"  {ticker}: volatility={volatility:.2f}")
                else:
                    # Use fallback data
                    company_data[ticker] = {
                        'name': ticker,
                        'market_cap': 0,
                        'volatility': data['volatility'],
                        'sector': data['sector']
                    }
                    logger.info(f"  {ticker}: using fallback data")
                
                time.sleep(0.5)  # Rate limiting
            except Exception as e:
                logger.warning(f"  {ticker}: {e}, using fallback")
                company_data[ticker] = {
                    'name': ticker,
                    'market_cap': 0,
                    'volatility': data['volatility'],
                    'sector': data['sector']
                }
        
        return company_data
    
    def call_ollama(self, prompt: str, max_tokens: int = 500) -> str:
        """Call Ollama gemma."""
        try:
            payload = {
                "model": "gemma",
                "prompt": prompt,
                "stream": False,
                "num_predict": max_tokens
            }
            
            response = requests.post(self.ollama_url, json=payload, timeout=30)
            if response.status_code == 200:
                return response.json().get('response', '').strip()
            else:
                logger.warning(f"Ollama error: {response.status_code}")
                return ""
        except Exception as e:
            logger.warning(f"Failed to call Ollama: {e}")
            return ""
    
    def analyze_new_holdings(self, company_data: Dict) -> List[Dict]:
        """Use LLM to determine institutional holdings of new companies."""
        logger.info("\n🏛️  Analyzing institutional holdings for new companies...")
        
        company_tickers = list(company_data.keys())
        institutions = [
            'Berkshire Hathaway', 'BlackRock', 'Vanguard', 'Fidelity',
            'State Street', 'JPMorgan', 'Bank of America', 'Charles Schwab'
        ]
        
        prompt = f"""As a financial analyst, determine realistic holdings:

New companies: {', '.join(company_tickers)}
Institutional investors: {', '.join(institutions)}

For each company-institution pair, estimate:
1. Would this institution likely hold this company? (Yes/No)
2. If yes, estimated dollar amount ($5M-$100M range)
3. Investment thesis (growth, income, risk exposure, etc.)

Format response as:
HOLDING: [Institution] holds [Company] for $[Amount]M due to [thesis]

Focus on realistic allocations based on fund strategy. Many institutions won't hold all companies."""
        
        response = self.call_ollama(prompt, max_tokens=600)
        holdings = []
        
        if response:
            logger.info("📊 LLM Insights on Holdings:")
            logger.info(response)
            self.llm_insights.append({"type": "holdings_analysis", "response": response})
            
            # Parse holdings from response
            lines = response.split('\n')
            for line in lines:
                if 'HOLDING:' in line:
                    holdings.append(line)
        
        return holdings
    
    def ingest_sector_edges(self, company_data: Dict) -> None:
        """Create IN_SECTOR edges for new companies."""
        logger.info("\n📍 Creating sector edges for new companies...")
        
        # Get existing nodes
        nodes_dict = self.graph.get('nodes', {})
        existing_keys = set(nodes_dict.keys()) if isinstance(nodes_dict, dict) else set()
        
        # Map sector names to their keys in the graph
        sector_mapping = {
            'Semiconductors & Tech': 'semiconductors_tech',
            'Technology': 'technology',
            'Fintech & Crypto': 'fintech_crypto',
        }
        
        for ticker, data in company_data.items():
            sector_name = data.get('sector', '')
            if not sector_name:
                continue
            
            # Get or create sector node
            sector_key = sector_mapping.get(sector_name, sector_name.lower().replace(' ', '_'))
            
            # Ensure sector exists in graph
            if sector_key not in existing_keys:
                sector_node = {
                    "key": sector_key,
                    "label": "Sector",
                    "name": sector_name
                }
                self.graph['nodes'][sector_key] = sector_node
                logger.info(f"  Added sector: {sector_name}")
            
            # Create IN_SECTOR edge
            edge = {
                "src": ticker,
                "dst": sector_key,
                "rel_type": "IN_SECTOR",
                "props": {
                    "confidence": 1.0
                }
            }
            
            self.new_edges.append(edge)
            self.graph['edges'].append(edge)
            logger.info(f"  ✅ Added edge: {ticker} IN_SECTOR {sector_key}")
    
    def ingest_new_companies(self, company_data: Dict) -> None:
        """Add new companies to graph."""
        logger.info("\n🏢 Ingesting new companies...")
        
        for ticker, data in company_data.items():
            # Create company node in correct format (matching existing graph structure)
            node = {
                "key": ticker,
                "label": "Company",
                "name": data['name'],
                "ticker": ticker,
                "volatility_score": data['volatility'],
                "sector": data['sector'],
                "market_cap": data.get('market_cap', 0),
                "cik": ""
            }
            
            self.new_nodes.append(node)
            # Add to dict-based nodes (not list)
            self.graph['nodes'][ticker] = node
            logger.info(f"✅ Added company: {ticker}")
    
    def ingest_new_institutions(self) -> None:
        """Add new institutions if not already present."""
        logger.info("\n🏦 Checking institutions...")
        
        # Get existing node keys from dict-based nodes
        nodes_dict = self.graph.get('nodes', {})
        existing_keys = set(nodes_dict.keys()) if isinstance(nodes_dict, dict) else set()
        existing_names = {n.get('name') for n in (nodes_dict.values() if isinstance(nodes_dict, dict) else nodes_dict)}
        
        for inst_name, inst_type in self.ADDITIONAL_INSTITUTIONS.items():
            if inst_name not in existing_keys and inst_name not in existing_names:
                # Create institution node in correct format
                node = {
                    "key": inst_name,
                    "label": "Institution",
                    "name": inst_name,
                    "institution_type": inst_type,
                    "region": ""
                }
                
                self.new_nodes.append(node)
                # Add to dict-based nodes
                self.graph['nodes'][inst_name] = node
                logger.info(f"✅ Added institution: {inst_name}")
            else:
                logger.info(f"ℹ️  Institution already exists: {inst_name}")
    
    def ingest_holdings_from_llm(self, llm_holdings: List[str]) -> None:
        """Parse and ingest holdings suggested by LLM."""
        logger.info("\n💼 Ingesting LLM-suggested holdings...")
        
        # Get existing nodes from dict-based structure
        nodes_dict = self.graph.get('nodes', {})
        if isinstance(nodes_dict, dict):
            existing_keys = set(nodes_dict.keys())
            existing_names = {n.get('name') for n in nodes_dict.values()}
        else:
            existing_keys = {n.get('key') for n in nodes_dict}
            existing_names = {n.get('name') for n in nodes_dict}
        
        for holding_line in llm_holdings:
            try:
                # Parse: "HOLDING: [Institution] holds [Company] for $[Amount]M due to [thesis]"
                if 'HOLDING:' not in holding_line:
                    continue
                
                # Simple parsing
                parts = holding_line.split('holds')
                if len(parts) < 2:
                    continue
                
                institution = parts[0].replace('HOLDING:', '').replace('[', '').replace(']', '').strip()
                rest = parts[1]
                
                company_parts = rest.split('for $')
                if len(company_parts) < 2:
                    continue
                
                company = company_parts[0].replace('[', '').replace(']', '').strip()
                amount_str = company_parts[1].split('M')[0].strip()
                
                try:
                    amount = float(amount_str)
                except:
                    amount = 25.0
                
                # Verify nodes exist (check both key and name)
                inst_key = institution if institution in existing_keys else (institution if institution in existing_names else None)
                comp_key = company if company in existing_keys else (company if company in existing_names else None)
                
                if not inst_key or not comp_key:
                    logger.debug(f"Skipping holding: {institution} -> {company} (nodes not found)")
                    continue
                
                # Create edge (use keys for src/dst)
                edge = {
                    "src": inst_key,
                    "dst": comp_key,
                    "rel_type": "INVESTED_IN",
                    "props": {
                        "value_usd": amount * 1_000_000,
                        "from_llm_analysis": True
                    }
                }
                
                self.new_edges.append(edge)
                self.graph['edges'].append(edge)
                logger.info(f"✅ Added holding: {institution} -> {company} (${amount}M)")
            except Exception as e:
                logger.debug(f"Failed to parse holding: {holding_line} ({e})")
    
    def save_enriched_graph(self) -> bool:
        """Save graph with new nodes and edges."""
        try:
            with open(self.graph_path, 'w') as f:
                json.dump(self.graph, f, indent=2)
            
            # Count nodes correctly (handle dict format)
            nodes = self.graph.get('nodes', {})
            node_count = len(nodes.values()) if isinstance(nodes, dict) else len(nodes)
            
            logger.info(f"\n✅ Graph saved successfully")
            logger.info(f"   New nodes added: {len(self.new_nodes)}")
            logger.info(f"   New edges added: {len(self.new_edges)}")
            logger.info(f"   Total nodes: {node_count}")
            logger.info(f"   Total edges: {len(self.graph.get('edges', []))}")
            
            return True
        except Exception as e:
            logger.error(f"❌ Failed to save graph: {e}")
            return False
    
    def save_ingestion_report(self) -> None:
        """Save ingestion report."""
        try:
            # Count nodes correctly (handle dict format)
            nodes = self.graph.get('nodes', {})
            node_count = len(nodes.values()) if isinstance(nodes, dict) else len(nodes)
            
            report = {
                "operation": "additional_data_ingestion",
                "new_nodes": len(self.new_nodes),
                "new_edges": len(self.new_edges),
                "total_nodes": node_count,
                "total_edges": len(self.graph.get('edges', [])),
                "new_companies": list(self.ADDITIONAL_COMPANIES.keys()),
                "llm_insights": self.llm_insights
            }
            
            report_path = Path("data/additional_ingestion_report.json")
            with open(report_path, 'w') as f:
                json.dump(report, f, indent=2)
            
            logger.info(f"📄 Report saved to {report_path}")
        except Exception as e:
            logger.error(f"Failed to save report: {e}")
    
    def ingest(self) -> bool:
        """Run complete ingestion process."""
        logger.info("=" * 70)
        logger.info("🚀 STARTING ADDITIONAL DATA INGESTION WITH LLM ANALYSIS")
        logger.info("=" * 70)
        
        # Load existing graph
        if not self.load_graph():
            return False
        
        # Fetch real company data
        company_data = self.fetch_company_data()
        
        # Add new companies to graph
        self.ingest_new_companies(company_data)
        
        # Add sector edges for new companies
        self.ingest_sector_edges(company_data)
        
        # Add new institutions
        self.ingest_new_institutions()
        
        # Get LLM holdings analysis
        llm_holdings = self.analyze_new_holdings(company_data)
        time.sleep(2)
        
        # Ingest holdings
        self.ingest_holdings_from_llm(llm_holdings)
        
        # Save enriched graph
        if not self.save_enriched_graph():
            return False
        
        # Save report
        self.save_ingestion_report()
        
        logger.info("\n" + "=" * 70)
        logger.info("✅ ADDITIONAL DATA INGESTION COMPLETE")
        logger.info("=" * 70)
        
        return True


def main():
    """Main execution."""
    ingestor = AdditionalDataIngestor()
    ingestor.ingest()


if __name__ == "__main__":
    main()
