from langgraph.graph import StateGraph, END
from langchain_openai import ChatOpenAI
from langchain_core.messages import HumanMessage, SystemMessage
from .models import Ticket, TicketRequest
from .vector_store import MilvusVectorStore
import json
import uuid
from datetime import datetime
import os
from dotenv import load_dotenv
from typing import TypedDict, List, Optional

load_dotenv()

class State(TypedDict):
    messages: List[str]
    current_intent: Optional[str]
    ticket_data: Optional[dict]
    knowledge_context: List[str]

class ITHelpdeskAgent:
    def __init__(self):
        self.llm = ChatOpenAI(
            model=os.getenv("OPENAI_MODEL"),
            openai_api_key=os.getenv("OPENAI_API_KEY")
        )
        self.vector_store = MilvusVectorStore()
        self.tickets_db = {}  # In-memory storage for demo
        self.graph = self._create_graph()
    
    def _create_graph(self):
        workflow = StateGraph(State)
        
        workflow.add_node("classify_intent", self.classify_intent)
        workflow.add_node("collect_ticket_info", self.collect_ticket_info)
        workflow.add_node("create_ticket", self.create_ticket)
        workflow.add_node("search_knowledge", self.search_knowledge)
        workflow.add_node("query_tickets", self.query_tickets)
        workflow.add_node("generate_response", self.generate_response)
        
        workflow.set_entry_point("classify_intent")
        
        workflow.add_conditional_edges(
            "classify_intent",
            self.route_intent,
            {
                "create_ticket": "collect_ticket_info",
                "search_knowledge": "search_knowledge",
                "query_tickets": "query_tickets",
                "general": "generate_response"
            }
        )
        
        workflow.add_edge("collect_ticket_info", "create_ticket")
        workflow.add_edge("create_ticket", "generate_response")
        workflow.add_edge("search_knowledge", "generate_response")
        workflow.add_edge("query_tickets", "generate_response")
        workflow.add_edge("generate_response", END)
        
        return workflow.compile()
    
    def classify_intent(self, state: State):
        messages = [
            SystemMessage(content="""Classify user intent into one of:
                - create_ticket: User wants to create a new IT support ticket (report a technical issue or request help). If the user specifies that they want to create a ticket, always return this intent. When this intent is triggered, always collect the following details before calling the ticket creation function: issue title, issue description, affected system.
                - search_knowledge: User is facing an issue or has a technical question needing knowledge base search (ask for guides, FAQs, troubleshooting). If the user reports a problem but does not explicitly request ticket creation, use this intent.
                - query_tickets: User wants to search, find, or ask about ticket details or ticket status (including requests to check, review, or get information about tickets). If the user asks anything related to ticket details, always return this intent.
                - general: General conversation or greeting (non-technical, introductory, or social message).

                Respond only with the intent name.
                """),
            HumanMessage(content=state["messages"][-1])
        ]
        
        response = self.llm.invoke(messages)
        state["current_intent"] = response.content.strip()
        return state
    
    def route_intent(self, state: State):
        return state["current_intent"]
    
    def collect_ticket_info(self, state: State):
        messages = [
            SystemMessage(content="""Extract ticket information from user message. 
            Return JSON with: title, description, priority (low/medium/high), category, user_email.
            If information is missing, ask for it."""),
            HumanMessage(content=state["messages"][-1])
        ]
        
        response = self.llm.invoke(messages)
        try:
            ticket_data = json.loads(response.content)
            state["ticket_data"] = ticket_data
        except:
            state["ticket_data"] = {"needs_more_info": True, "response": response.content}
        
        return state
    
    def create_ticket(self, state: State):
        if state["ticket_data"] and "needs_more_info" not in state["ticket_data"]:
            ticket_id = str(uuid.uuid4())
            ticket = Ticket(
                id=ticket_id,
                title=state["ticket_data"]["title"],
                description=state["ticket_data"]["description"],
                priority=state["ticket_data"].get("priority", "medium"),
                category=state["ticket_data"]["category"],
                user_email=state["ticket_data"]["user_email"],
                created_at=datetime.now(),
                updated_at=datetime.now()
            )
            self.tickets_db[ticket_id] = ticket
            state["ticket_data"]["created_ticket_id"] = ticket_id
        
        return state
    
    def search_knowledge(self, state: State):
        query = state["messages"][-1]
        knowledge_results = self.vector_store.search(query)
        state["knowledge_context"] = knowledge_results
        return state
    
    def query_tickets(self, state: State):
        # Simple ticket query - in real implementation, parse user query for specific filters
        tickets = list(self.tickets_db.values())
        state["knowledge_context"] = [f"Ticket {t.id}: {t.title} - Status: {t.status}" for t in tickets[-5:]]
        return state
    
    def generate_response(self, state: State):
        context = ""
        if state["knowledge_context"]:
            context = f"Knowledge Base Context:\n{chr(10).join(state['knowledge_context'])}\n\n"
        
        if state["ticket_data"]:
            if "created_ticket_id" in state["ticket_data"]:
                context += f"Created Ticket ID: {state['ticket_data']['created_ticket_id']}\n"
            elif "needs_more_info" in state["ticket_data"]:
                state["messages"].append(state["ticket_data"]["response"])
                return state
        
        messages = [
            SystemMessage(content=f"""You are an IT helpdesk assistant. Use the context below to provide helpful responses.
            
            {context}
            
            Be concise and helpful. If creating tickets, confirm the details. If answering questions, use the knowledge base context."""),
            HumanMessage(content=state["messages"][-1])
        ]
        
        response = self.llm.invoke(messages)
        state["messages"].append(response.content)
        return state
    
    def process_message(self, message: str):
        state = {
            "messages": [message],
            "current_intent": None,
            "ticket_data": None,
            "knowledge_context": []
        }
        result = self.graph.invoke(state)
        return result["messages"][-1] if result["messages"] else "No response generated"