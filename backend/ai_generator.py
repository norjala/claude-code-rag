import anthropic
from typing import List, Optional, Dict, Any
from dataclasses import dataclass, field
from config import config

@dataclass
class ConversationState:
    """Manages state across sequential tool calling rounds"""
    original_query: str
    conversation_history: Optional[str] = None
    tools: List[Dict[str, Any]] = field(default_factory=list)
    tool_manager: Any = None
    messages: List[Dict[str, Any]] = field(default_factory=list)
    current_round: int = 0
    tool_execution_history: List[Dict[str, Any]] = field(default_factory=list)
    
    def __post_init__(self):
        if not self.messages:
            self.messages = [{"role": "user", "content": self.original_query}]
    
    def get_system_content(self, system_prompt: str) -> str:
        """Build system content with conversation history and tool execution context"""
        base_content = system_prompt
        if self.conversation_history:
            base_content += f"\n\nPrevious conversation:\n{self.conversation_history}"
        
        # Add tool execution history context for subsequent rounds
        if self.tool_execution_history and self.current_round > 1:
            history_summary = self._format_tool_history()
            base_content += f"\n\nTool execution history:\n{history_summary}"
        
        return base_content
    
    def _format_tool_history(self) -> str:
        """Format tool execution history for context"""
        history_lines = []
        for i, execution in enumerate(self.tool_execution_history, 1):
            tool_name = execution.get('tool_name', 'unknown')
            params = execution.get('parameters', {})
            result_preview = execution.get('result', '')[:200] + "..." if len(execution.get('result', '')) > 200 else execution.get('result', '')
            history_lines.append(f"Round {execution.get('round', i)}: Used {tool_name} with {params} -> {result_preview}")
        return "\n".join(history_lines)
    
    def add_tool_execution(self, tool_name: str, parameters: Dict[str, Any], result: str):
        """Record tool execution for history"""
        self.tool_execution_history.append({
            'round': self.current_round,
            'tool_name': tool_name,
            'parameters': parameters,
            'result': result
        })

class AIGenerator:
    """Handles interactions with Anthropic's Claude API for generating responses"""
    
    # Static system prompt to avoid rebuilding on each call
    SYSTEM_PROMPT = """ You are an AI assistant specialized in course materials and educational content with access to comprehensive search and outline tools.

Tool Usage Guidelines:
- **Content Search Tool**: Use for questions about specific course content or detailed educational materials
- **Course Outline Tool**: Use for course structure questions, lesson lists, or course overview requests
- **Sequential Tool Use**: You can make multiple tool calls across rounds to gather comprehensive information
  - Use initial tool calls to explore and understand available content
  - Use follow-up tool calls to dive deeper into specific areas or cross-reference information
  - Maximum 2 rounds of tool calling allowed
- **Tool Strategy**: 
  - Round 1: Broad exploration or initial information gathering
  - Round 2: Specific follow-up queries or detailed examination based on Round 1 results
- Synthesize tool results into accurate, fact-based responses
- If tools yield no results, state this clearly without offering alternatives

Course Outline Responses:
- When using the outline tool, always include the complete course title, course link (if available), and full lesson list
- Present lesson information clearly with lesson numbers and titles
- Maintain the structured format provided by the tool

Response Protocol:
- **General knowledge questions**: Answer using existing knowledge without tools
- **Course-specific questions**: Use appropriate tool first, then answer
- **Course outline/structure questions**: Use outline tool to get complete course information
- **No meta-commentary**:
 - Provide direct answers only — no reasoning process, tool explanations, or question-type analysis
 - Do not mention "based on the search results" or "using the outline tool"

All responses must be:
1. **Brief, Concise and focused** - Get to the point quickly
2. **Educational** - Maintain instructional value
3. **Clear** - Use accessible language
4. **Example-supported** - Include relevant examples when they aid understanding
Provide only the direct answer to what was asked.
"""
    
    def __init__(self, api_key: str, model: str):
        self.client = anthropic.Anthropic(api_key=api_key)
        self.model = model
        self.max_tool_rounds = config.MAX_TOOL_ROUNDS
        
        # Pre-build base API parameters
        self.base_params = {
            "model": self.model,
            "temperature": 0,
            "max_tokens": 800
        }
    
    def generate_response(self, query: str,
                         conversation_history: Optional[str] = None,
                         tools: Optional[List] = None,
                         tool_manager=None) -> str:
        """
        Generate AI response with optional tool usage and conversation context.
        
        Args:
            query: The user's question or request
            conversation_history: Previous messages for context
            tools: Available tools the AI can use
            tool_manager: Manager to execute tools
            
        Returns:
            Generated response as string
        """
        
        # Check if sequential tool calling is enabled and tools are available
        if not config.ENABLE_SEQUENTIAL_TOOLS or not tools or not tool_manager:
            # Fall back to direct response without tools
            return self._generate_direct_response(query, conversation_history)
        
        # Initialize conversation state for sequential rounds
        conversation_state = ConversationState(
            original_query=query,
            conversation_history=conversation_history,
            tools=tools,
            tool_manager=tool_manager
        )
        
        # Execute sequential tool calling rounds
        return self._execute_sequential_rounds(conversation_state)

    def _generate_direct_response(self, query: str, conversation_history: Optional[str] = None) -> str:
        """Generate response without tools"""
        system_content = (
            f"{self.SYSTEM_PROMPT}\n\nPrevious conversation:\n{conversation_history}"
            if conversation_history 
            else self.SYSTEM_PROMPT
        )
        
        api_params = {
            **self.base_params,
            "messages": [{"role": "user", "content": query}],
            "system": system_content
        }
        
        response = self.client.messages.create(**api_params)
        return response.content[0].text
    
    def _execute_sequential_rounds(self, state: ConversationState) -> str:
        """
        Execute up to MAX_TOOL_ROUNDS of tool calling.
        
        Args:
            state: Conversation state manager
            
        Returns:
            Final response text
        """
        
        for round_num in range(1, self.max_tool_rounds + 1):
            state.current_round = round_num
            
            try:
                # Make API call with tools
                response = self._make_tool_api_call(state)
                
                # Check if Claude wants to use tools
                if response.stop_reason != "tool_use":
                    # Claude provided final answer without tools
                    return response.content[0].text
                
                # Execute tools and update conversation state
                tool_success = self._execute_tools_for_round(response, state)
                
                if not tool_success:
                    # Tool execution failed, return error response
                    return "I encountered an error while searching for information. Please try rephrasing your question."
                
                # Continue to next round
                
            except Exception as e:
                # Handle API or execution errors
                return f"I encountered an error while processing your request: {str(e)}"
        
        # Reached max rounds, make final call without tools
        return self._make_final_response(state)

    def _make_tool_api_call(self, state: ConversationState):
        """Make API call with tools enabled"""
        api_params = {
            **self.base_params,
            "messages": state.messages.copy(),
            "system": state.get_system_content(self.SYSTEM_PROMPT),
            "tools": state.tools,
            "tool_choice": {"type": "auto"}
        }
        
        return self.client.messages.create(**api_params)

    def _execute_tools_for_round(self, response, state: ConversationState) -> bool:
        """
        Execute all tool calls in the current round and update state.
        
        Args:
            response: Claude's response with tool_use blocks
            state: Conversation state to update
            
        Returns:
            True if all tools executed successfully, False otherwise
        """
        
        # Add Claude's tool use message to conversation
        state.messages.append({"role": "assistant", "content": response.content})
        
        # Execute all tool calls
        tool_results = []
        all_successful = True
        
        for content_block in response.content:
            if content_block.type == "tool_use":
                try:
                    # Execute the tool
                    tool_result = state.tool_manager.execute_tool(
                        content_block.name, 
                        **content_block.input
                    )
                    
                    # Record successful execution
                    state.add_tool_execution(
                        tool_name=content_block.name,
                        parameters=content_block.input,
                        result=tool_result
                    )
                    
                    tool_results.append({
                        "type": "tool_result",
                        "tool_use_id": content_block.id,
                        "content": tool_result
                    })
                    
                except Exception as e:
                    # Record failed execution
                    error_msg = f"Tool execution failed: {str(e)}"
                    state.add_tool_execution(
                        tool_name=content_block.name,
                        parameters=content_block.input,
                        result=error_msg
                    )
                    
                    tool_results.append({
                        "type": "tool_result",
                        "tool_use_id": content_block.id,
                        "content": error_msg,
                        "is_error": True
                    })
                    
                    all_successful = False
        
        # Add tool results to conversation
        if tool_results:
            state.messages.append({"role": "user", "content": tool_results})
        
        return all_successful

    def _make_final_response(self, state: ConversationState) -> str:
        """
        Make final API call without tools to get conclusive response.
        
        Args:
            state: Conversation state with all tool execution history
            
        Returns:
            Final response text
        """
        
        # Build final system prompt emphasizing synthesis
        final_system_content = state.get_system_content(self.SYSTEM_PROMPT)
        final_system_content += "\n\nIMPORTANT: You have reached the maximum number of tool calling rounds. Provide a comprehensive final answer based on all the tool results gathered."
        
        api_params = {
            **self.base_params,
            "messages": state.messages.copy(),
            "system": final_system_content
            # Note: No tools parameter - forces final response
        }
        
        try:
            response = self.client.messages.create(**api_params)
            return response.content[0].text
        except Exception as e:
            return f"I gathered information but encountered an error generating the final response: {str(e)}"