"""Query engine for hybrid search with OpenAI and agentic retrieval."""

import logging
from typing import List, Optional, Dict, Any
from llama_index.core import VectorStoreIndex, Settings
from llama_index.core.query_engine import RetrieverQueryEngine
from llama_index.core.schema import NodeWithScore, QueryBundle
from llama_index.core.tools import QueryEngineTool, ToolMetadata
from llama_index.llms.openai import OpenAI
from llama_index.embeddings.fastembed import FastEmbedEmbedding

logger = logging.getLogger(__name__)


class QueryEngine:
    """Query engine with hybrid search and agentic retrieval support."""
    
    def __init__(
        self,
        index: VectorStoreIndex,
        openai_api_key: str,
        openai_model: str = "gpt-4.1-mini",
        openai_temperature: float = 0.1,
        similarity_top_k: int = 5,
        sparse_top_k: int = 12,
        alpha: float = 0.5,
        vector_store_query_mode: str = "hybrid",
        use_agentic: bool = True,
    ):
        """
        Initialize query engine.
        
        Args:
            index: VectorStoreIndex to query
            openai_api_key: OpenAI API key
            openai_model: OpenAI model name
            openai_temperature: Temperature for OpenAI
            similarity_top_k: Top K results to return after fusion
            sparse_top_k: Top K for sparse and dense retrieval
            alpha: Alpha parameter for hybrid fusion
            vector_store_query_mode: Query mode (hybrid, default, or sparse)
            use_agentic: Use agentic retrieval (ReAct agent) instead of direct query
        """
        self.index = index
        self.similarity_top_k = similarity_top_k
        self.sparse_top_k = sparse_top_k
        self.alpha = alpha
        self.vector_store_query_mode = vector_store_query_mode
        self.use_agentic = use_agentic
        
        # Initialize OpenAI LLM
        logger.info(f"Initializing OpenAI LLM with model: {openai_model}")
        self.llm = OpenAI(
            api_key=openai_api_key,
            model=openai_model,
            temperature=openai_temperature,
        )
        
        # Set LLM in settings
        Settings.llm = self.llm
        
        # Create query engine and agent
        self._create_query_engine()
        if self.use_agentic:
            self._create_agent()
    
    def _create_query_engine(self):
        """Create the query engine with specified parameters."""
        if self.vector_store_query_mode == "hybrid":
            logger.info(
                f"Creating hybrid query engine with similarity_top_k={self.similarity_top_k}, "
                f"sparse_top_k={self.sparse_top_k}, alpha={self.alpha}"
            )
            self.query_engine = self.index.as_query_engine(
                similarity_top_k=self.similarity_top_k,
                sparse_top_k=self.sparse_top_k,
                alpha=self.alpha,
                vector_store_query_mode="hybrid",
            )
        else:
            logger.info(
                f"Creating query engine with similarity_top_k={self.similarity_top_k}, "
                f"mode={self.vector_store_query_mode}"
            )
            self.query_engine = self.index.as_query_engine(
                similarity_top_k=self.similarity_top_k,
                vector_store_query_mode=self.vector_store_query_mode,
            )
    
    def _create_agent(self):
        """Create the OpenAI agent with retrieval tools."""
        logger.info("Creating OpenAI agent for agentic retrieval")
        
        # Create query engine tool for the agent
        query_engine_tool = QueryEngineTool(
            query_engine=self.query_engine,
            metadata=ToolMetadata(
                name="document_search",
                description=(
                    "Useful for searching and retrieving information from the ingested documents. "
                    "Use this tool when you need to find specific information, facts, or context "
                    "from the document collection. The search uses hybrid retrieval combining "
                    "semantic search and keyword matching for best results."
                ),
            ),
        )
        
        # Create OpenAI agent with the query tool
        try:
            from llama_index.agent.openai import OpenAIAgent
            
            self.agent = OpenAIAgent.from_tools(
                tools=[query_engine_tool],
                llm=self.llm,
                verbose=True,
                max_function_calls=10,
            )
            logger.info("OpenAI agent created successfully")
        except ImportError as e:
            logger.error(f"Failed to import OpenAIAgent: {e}")
            logger.info("Please install: pip install llama-index-agent-openai")
            self.agent = None
            self.use_agentic = False
        except Exception as e:
            logger.error(f"Failed to create OpenAI agent: {e}")
            logger.info("Falling back to simple query engine without agent")
            self.agent = None
            self.use_agentic = False
    
    def query(self, query_text: str, use_agent: Optional[bool] = None) -> Dict[str, Any]:
        """
        Execute a query.
        
        Args:
            query_text: Query string
            use_agent: Override to use agent or not (defaults to instance setting)
            
        Returns:
            Dictionary containing response and metadata
        """
        use_agent_mode = use_agent if use_agent is not None else self.use_agentic
        
        if use_agent_mode and hasattr(self, 'agent'):
            logger.info(f"Executing agentic query: {query_text}")
            return self._query_with_agent(query_text)
        else:
            logger.info(f"Executing direct query: {query_text}")
            return self._query_direct(query_text)
    
    def _query_direct(self, query_text: str) -> Dict[str, Any]:
        """Execute a direct query without agent."""
        try:
            response = self.query_engine.query(query_text)
            
            # Extract source nodes
            sources = []
            if hasattr(response, 'source_nodes'):
                for node in response.source_nodes:
                    source_info = {
                        "text": node.node.get_content(),
                        "score": node.score,
                        "metadata": node.node.metadata,
                    }
                    sources.append(source_info)
            
            result = {
                "response": str(response),
                "sources": sources,
                "query": query_text,
                "mode": "direct",
            }
            
            logger.info(f"Direct query completed with {len(sources)} source nodes")
            return result
            
        except Exception as e:
            logger.error(f"Error executing direct query: {str(e)}")
            raise
    
    def _query_with_agent(self, query_text: str) -> Dict[str, Any]:
        """Execute a query using the OpenAI agent."""
        try:
            response = self.agent.chat(query_text)
            
            # Extract source nodes from agent response
            sources = []
            if hasattr(response, 'source_nodes') and response.source_nodes:
                for node in response.source_nodes:
                    source_info = {
                        "text": node.node.get_content(),
                        "score": node.score if hasattr(node, 'score') else None,
                        "metadata": node.node.metadata,
                    }
                    sources.append(source_info)
            elif hasattr(response, 'sources') and response.sources:
                # Alternative source format
                for source in response.sources:
                    if hasattr(source, 'raw_output'):
                        source_info = {
                            "text": str(source.raw_output),
                            "score": None,
                            "metadata": {},
                        }
                        sources.append(source_info)
            
            result = {
                "response": str(response),
                "sources": sources,
                "query": query_text,
                "mode": "agentic",
            }
            
            logger.info(f"Agentic query completed with {len(sources)} source nodes")
            return result
            
        except Exception as e:
            logger.error(f"Error executing agentic query: {str(e)}")
            raise
    
    async def aquery(self, query_text: str, use_agent: Optional[bool] = None) -> Dict[str, Any]:
        """
        Execute an async query.
        
        Args:
            query_text: Query string
            use_agent: Override to use agent or not (defaults to instance setting)
            
        Returns:
            Dictionary containing response and metadata
        """
        use_agent_mode = use_agent if use_agent is not None else self.use_agentic
        
        if use_agent_mode and hasattr(self, 'agent'):
            logger.info(f"Executing async agentic query: {query_text}")
            return await self._aquery_with_agent(query_text)
        else:
            logger.info(f"Executing async direct query: {query_text}")
            return await self._aquery_direct(query_text)
    
    async def _aquery_direct(self, query_text: str) -> Dict[str, Any]:
        """Execute an async direct query without agent."""
        try:
            response = await self.query_engine.aquery(query_text)
            
            # Extract source nodes
            sources = []
            if hasattr(response, 'source_nodes'):
                for node in response.source_nodes:
                    source_info = {
                        "text": node.node.get_content(),
                        "score": node.score,
                        "metadata": node.node.metadata,
                    }
                    sources.append(source_info)
            
            result = {
                "response": str(response),
                "sources": sources,
                "query": query_text,
                "mode": "direct",
            }
            
            logger.info(f"Async direct query completed with {len(sources)} source nodes")
            return result
            
        except Exception as e:
            logger.error(f"Error executing async direct query: {str(e)}")
            raise
    
    async def _aquery_with_agent(self, query_text: str) -> Dict[str, Any]:
        """Execute an async query using the OpenAI agent."""
        try:
            # Check if agent has async chat method
            if hasattr(self.agent, 'achat'):
                response = await self.agent.achat(query_text)
            else:
                # Use sync chat in async context
                import asyncio
                response = await asyncio.to_thread(self.agent.chat, query_text)
            
            # Extract source nodes from agent response
            sources = []
            if hasattr(response, 'source_nodes') and response.source_nodes:
                for node in response.source_nodes:
                    source_info = {
                        "text": node.node.get_content(),
                        "score": node.score if hasattr(node, 'score') else None,
                        "metadata": node.node.metadata,
                    }
                    sources.append(source_info)
            elif hasattr(response, 'sources') and response.sources:
                # Alternative source format
                for source in response.sources:
                    if hasattr(source, 'raw_output'):
                        source_info = {
                            "text": str(source.raw_output),
                            "score": None,
                            "metadata": {},
                        }
                        sources.append(source_info)
            
            result = {
                "response": str(response),
                "sources": sources,
                "query": query_text,
                "mode": "agentic",
            }
            
            logger.info(f"Async agentic query completed with {len(sources)} source nodes")
            return result
            
        except Exception as e:
            logger.error(f"Error executing async agentic query: {str(e)}")
            raise
    
    def update_parameters(
        self,
        similarity_top_k: Optional[int] = None,
        sparse_top_k: Optional[int] = None,
        alpha: Optional[float] = None,
        vector_store_query_mode: Optional[str] = None,
        use_agentic: Optional[bool] = None,
    ):
        """
        Update query parameters and recreate query engine.
        
        Args:
            similarity_top_k: Top K results to return after fusion
            sparse_top_k: Top K for sparse and dense retrieval
            alpha: Alpha parameter for hybrid fusion
            vector_store_query_mode: Query mode (hybrid, default, or sparse)
            use_agentic: Enable or disable agentic retrieval
        """
        if similarity_top_k is not None:
            self.similarity_top_k = similarity_top_k
        if sparse_top_k is not None:
            self.sparse_top_k = sparse_top_k
        if alpha is not None:
            self.alpha = alpha
        if vector_store_query_mode is not None:
            self.vector_store_query_mode = vector_store_query_mode
        if use_agentic is not None:
            self.use_agentic = use_agentic
        
        logger.info("Updating query engine parameters")
        self._create_query_engine()
        
        if self.use_agentic:
            self._create_agent()

