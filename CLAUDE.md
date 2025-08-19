# Claude Code Assistant Guide - Course Materials RAG System

## Project Overview

This is a **Course Materials RAG (Retrieval-Augmented Generation) System** - a full-stack web application that enables users to query course materials and receive intelligent, context-aware responses. The system uses ChromaDB for vector storage, Anthropic's Claude for AI generation, and provides a web interface for interaction.

## Quick Start Commands

### Development Setup
```bash
# Install dependencies
uv sync

# Set up environment
cp .env.example .env
# Edit .env and add your ANTHROPIC_API_KEY

# Run the application
chmod +x run.sh
./run.sh
```

### Code Quality Tools
```bash
# Format code automatically
./scripts/format.sh

# Check code quality (linting, formatting, type checking)
./scripts/lint.sh

# Run tests
./scripts/test.sh

# Full quality pipeline (format + lint + test)
./scripts/quality.sh
```

### Manual Start
```bash
cd backend
uv run uvicorn app:app --reload --port 8000
```

### Access Points
- **Web Interface**: http://localhost:8000
- **API Documentation**: http://localhost:8000/docs

## Architecture Overview

### Tech Stack
- **Backend**: FastAPI + Python 3.13+
- **Vector Database**: ChromaDB 1.0.15
- **AI Model**: Anthropic Claude Sonnet 4 (claude-sonnet-4-20250514)
- **Embeddings**: SentenceTransformers (all-MiniLM-L6-v2)
- **Frontend**: Vanilla HTML/CSS/JS with Marked.js for markdown rendering
- **Package Manager**: uv

### System Architecture

```
┌─────────────────┐    ┌─────────────────┐    ┌─────────────────┐
│   Frontend      │    │   FastAPI       │    │   ChromaDB      │
│   (Vanilla JS)  │◄──►│   Backend       │◄──►│   Vector Store  │
│                 │    │                 │    │                 │
└─────────────────┘    └─────────────────┘    └─────────────────┘
                              │
                              ▼
                       ┌─────────────────┐
                       │   Anthropic     │
                       │   Claude API    │
                       └─────────────────┘
```

## Core Components

### Backend Components (`/backend/`)

#### 1. **app.py** - Main FastAPI Application
- Serves as the main entry point
- Handles CORS and middleware setup
- Provides API endpoints:
  - `POST /api/query` - Process user queries
  - `GET /api/courses` - Get course statistics
- Auto-loads documents from `/docs` on startup
- Serves frontend static files

#### 2. **rag_system.py** - Main Orchestrator
- Coordinates all system components
- Handles document loading and querying
- Methods:
  - `add_course_document()` - Add single course
  - `add_course_folder()` - Bulk add courses
  - `query()` - Process user queries with tools
  - `get_course_analytics()` - Get system stats

#### 3. **document_processor.py** - Document Processing
- Processes course documents with expected format:
  ```
  Course Title: [title]
  Course Link: [url]
  Course Instructor: [instructor]
  
  Lesson 0: Introduction
  Lesson Link: [url]
  [content...]
  ```
- Intelligent text chunking (800 chars, 100 overlap)
- Handles PDF, DOCX, and TXT files

#### 4. **vector_store.py** - ChromaDB Interface
- Two collections:
  - `course_catalog` - Course metadata
  - `course_content` - Actual content chunks
- Smart course name resolution
- Flexible filtering by course and lesson

#### 5. **ai_generator.py** - Claude Integration
- Uses Claude Sonnet 4 model
- Tool-based search system
- Conversation history management
- System prompt optimized for educational content

#### 6. **search_tools.py** - Tool System
- Implements search tools for Claude
- `CourseSearchTool` - Semantic search with filters
- `ToolManager` - Manages available tools
- Source tracking for UI display

#### 7. **session_manager.py** - Conversation Management
- Manages user sessions and conversation history
- Configurable history limits (default: 2 exchanges)

#### 8. **models.py** - Data Models
- Pydantic models for type safety:
  - `Course` - Course metadata
  - `Lesson` - Individual lessons
  - `CourseChunk` - Text chunks for vector storage

#### 9. **config.py** - Configuration
- Centralized configuration using environment variables
- Key settings:
  - `CHUNK_SIZE: 800` - Text chunk size
  - `CHUNK_OVERLAP: 100` - Overlap between chunks
  - `MAX_RESULTS: 5` - Search results limit
  - `MAX_HISTORY: 2` - Conversation history limit

### Frontend (`/frontend/`)

#### Simple, Modern Interface
- **index.html** - Single-page application
- **script.js** - Handles chat functionality and API calls
- **style.css** - Dark theme with responsive design
- Features:
  - Real-time chat interface
  - Course statistics sidebar
  - Suggested questions
  - Markdown rendering for responses
  - Source attribution

## Course Document Format

The system expects course documents in this specific format:

```
Course Title: [Full Course Title]
Course Link: [Optional URL]
Course Instructor: [Instructor Name]

Lesson 0: Introduction
Lesson Link: [Optional lesson URL]
[Lesson content...]

Lesson 1: Next Topic
Lesson Link: [Optional lesson URL]
[Lesson content...]
```

## Key Development Patterns

### 1. **Modular Architecture**
- Each component has a single responsibility
- Clear separation between data processing, storage, and generation
- Dependency injection pattern with config

### 2. **Tool-Based AI Interaction**
- Claude uses tools to search course content
- Tools provide structured access to vector database
- Source tracking for transparency

### 3. **Session Management**
- Maintains conversation context
- Automatic session creation
- Configurable history limits

### 4. **Error Handling**
- Graceful fallbacks throughout the system
- User-friendly error messages
- Logging for debugging

### 5. **Performance Optimization**
- Efficient chunking strategy
- Vector similarity search
- Prompt caching-ready structure

## File Structure

```
Claude-Code-RAG/
├── README.md                    # Setup and usage instructions
├── pyproject.toml              # Python dependencies and project config
├── main.py                     # Simple entry point (not used in web app)
├── run.sh                      # Quick start script
├── uv.lock                     # Dependency lock file
├── .env.example                # Environment template
├── backend/                    # Core application logic
│   ├── app.py                  # FastAPI main application
│   ├── rag_system.py           # Main orchestrator
│   ├── document_processor.py   # Document parsing and chunking
│   ├── vector_store.py         # ChromaDB interface
│   ├── ai_generator.py         # Claude API integration
│   ├── search_tools.py         # Tool system for Claude
│   ├── session_manager.py      # Conversation management
│   ├── models.py               # Pydantic data models
│   ├── config.py               # Configuration management
│   └── chroma_db/              # ChromaDB storage directory
├── frontend/                   # Web interface
│   ├── index.html              # Main page
│   ├── script.js               # JavaScript functionality
│   └── style.css               # Styles and theming
└── docs/                       # Course materials storage
    ├── course1_script.txt
    ├── course2_script.txt
    └── ...
```

## Common Development Tasks

### Code Quality Workflow
1. **Before committing**: Run `./scripts/quality.sh` to format, lint, and test
2. **Quick formatting**: Use `./scripts/format.sh` for automatic code formatting
3. **Check code quality**: Use `./scripts/lint.sh` for linting and type checking
4. **Run tests**: Use `./scripts/test.sh` for test execution

### Adding New Course Documents
1. Place files in `/docs/` directory
2. Follow the expected format (see above)
3. Restart application or use API to reload

### Modifying AI Behavior
- Edit system prompt in `ai_generator.py`
- Adjust configuration in `config.py`
- Modify tool definitions in `search_tools.py`

### Frontend Changes
- Edit HTML/CSS/JS files in `/frontend/`
- Files are served with no-cache headers in development
- Changes visible immediately on refresh

### Database Management
- ChromaDB files stored in `backend/chroma_db/`
- Clear data by calling `clear_all_data()` method
- Automatic deduplication prevents duplicate courses

## Environment Variables

Required in `.env` file:
```bash
ANTHROPIC_API_KEY=your_anthropic_api_key_here
```

## Testing and Debugging

### Logs and Monitoring
- Application logs visible in terminal
- FastAPI automatic API documentation at `/docs`
- Course loading status shown on startup

### Common Issues
1. **Missing API Key**: Check `.env` file setup
2. **No Courses Loading**: Verify `/docs/` directory and file format
3. **Search Not Working**: Check ChromaDB initialization

## Dependencies

Key dependencies from `pyproject.toml`:
- `chromadb==1.0.15` - Vector database
- `anthropic==0.58.2` - Claude API client
- `sentence-transformers==5.0.0` - Text embeddings
- `fastapi==0.116.1` - Web framework
- `uvicorn==0.35.0` - ASGI server
- `python-dotenv==1.1.1` - Environment management

### Development Dependencies
- `black>=24.0.0` - Code formatting
- `ruff>=0.3.0` - Fast Python linter and formatter
- `mypy>=1.8.0` - Static type checking
- `pytest>=8.4.1` - Testing framework

## Performance Considerations

- **Chunking Strategy**: 800 characters with 100 overlap optimizes retrieval quality
- **Vector Search**: Limited to 5 results by default for response quality
- **Memory Usage**: ChromaDB stores vectors efficiently on disk
- **API Costs**: Claude API calls optimized with focused prompts

This system provides a solid foundation for course material question-answering with room for expansion into other document types and AI capabilities.