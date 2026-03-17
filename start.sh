#!/usr/bin/env bash
# CHOTU Quick Start Script
# Run: chmod +x start.sh && ./start.sh

set -e

GREEN='\033[0;32m'
CYAN='\033[0;36m'
YELLOW='\033[1;33m'
RED='\033[0;31m'
NC='\033[0m'

echo -e "${CYAN}"
echo "  ██████╗ ███████╗██╗   ██╗███╗   ███╗██╗███╗   ██╗██████╗ "
echo "  ██╔══██╗██╔════╝██║   ██║████╗ ████║██║████╗  ██║██╔══██╗"
echo "  ██║  ██║█████╗  ██║   ██║██╔████╔██║██║██╔██╗ ██║██║  ██║"
echo "  ██║  ██║██╔══╝  ╚██╗ ██╔╝██║╚██╔╝██║██║██║╚██╗██║██║  ██║"
echo "  ██████╔╝███████╗ ╚████╔╝ ██║ ╚═╝ ██║██║██║ ╚████║██████╔╝"
echo "  ╚═════╝ ╚══════╝  ╚═══╝  ╚═╝     ╚═╝╚═╝╚═╝  ╚═══╝╚═════╝"
echo -e "${NC}"
echo -e "  ${YELLOW}Local Autonomous AI Software Engineer${NC}"
echo ""

# ── 1. Check Python ────────────────────────────────────────────────────────────
echo -e "${CYAN}[1/5] Checking Python...${NC}"
if ! command -v python3 &> /dev/null; then
    echo -e "${RED}Python 3 not found. Install Python 3.10+ first.${NC}"
    exit 1
fi
PYTHON_VER=$(python3 -c "import sys; print(f'{sys.version_info.major}.{sys.version_info.minor}')")
echo -e "  ${GREEN}✓ Python ${PYTHON_VER}${NC}"

# ── 2. Virtual environment ─────────────────────────────────────────────────────
echo -e "${CYAN}[2/5] Setting up virtual environment...${NC}"
if [ ! -d "venv" ]; then
    python3 -m venv venv
    echo -e "  ${GREEN}✓ Created venv/${NC}"
else
    echo -e "  ${GREEN}✓ venv/ already exists${NC}"
fi

# Activate
if [[ "$OSTYPE" == "msys" || "$OSTYPE" == "win32" ]]; then
    source venv/Scripts/activate
else
    source venv/bin/activate
fi

# ── 3. Install dependencies ────────────────────────────────────────────────────
echo -e "${CYAN}[3/5] Installing dependencies...${NC}"
pip install --quiet --upgrade pip
pip install --quiet -r requirements.txt
pip install --quiet -e .
echo -e "  ${GREEN}✓ Dependencies installed${NC}"

# ── 4. Initialize CHOTU ──────────────────────────────────────────────────────
echo -e "${CYAN}[4/5] Initializing CHOTU...${NC}"
chotu init
echo -e "  ${GREEN}✓ Config created${NC}"

# ── 5. Check Ollama ────────────────────────────────────────────────────────────
echo -e "${CYAN}[5/5] Checking Ollama...${NC}"
if command -v ollama &> /dev/null; then
    echo -e "  ${GREEN}✓ Ollama is installed${NC}"
    
    # Check if running
    if curl -s http://localhost:11434/api/tags > /dev/null 2>&1; then
        echo -e "  ${GREEN}✓ Ollama is running${NC}"
        MODELS=$(ollama list 2>/dev/null | tail -n +2 | awk '{print $1}' | tr '\n' ' ')
        if [ -n "$MODELS" ]; then
            echo -e "  ${GREEN}✓ Models: ${MODELS}${NC}"
        else
            echo -e "  ${YELLOW}⚠ No models pulled yet${NC}"
            echo ""
            echo -e "  ${YELLOW}Pull recommended models:${NC}"
            echo -e "  ${CYAN}  ollama pull deepseek-coder:6.7b${NC}   # ~4GB, for coding"
            echo -e "  ${CYAN}  ollama pull llama3:8b${NC}             # ~5GB, for planning"
            echo -e "  ${CYAN}  ollama pull nomic-embed-text${NC}       # ~274MB, required for indexing"
            echo ""
            echo -e "  ${YELLOW}Low RAM? Use these instead:${NC}"
            echo -e "  ${CYAN}  ollama pull deepseek-coder:1.3b${NC}"
            echo -e "  ${CYAN}  ollama pull nomic-embed-text${NC}"
        fi
    else
        echo -e "  ${YELLOW}⚠ Ollama not running. Start it in another terminal: ollama serve${NC}"
    fi
else
    echo -e "  ${YELLOW}⚠ Ollama not found. Install from: https://ollama.com${NC}"
fi

# ── Done ───────────────────────────────────────────────────────────────────────
echo ""
echo -e "${GREEN}══════════════════════════════════════════════${NC}"
echo -e "${GREEN}  CHOTU is ready!${NC}"
echo -e "${GREEN}══════════════════════════════════════════════${NC}"
echo ""
echo -e "  ${YELLOW}Activate environment:${NC}"
echo -e "  ${CYAN}  source venv/bin/activate${NC}"
echo ""
echo -e "  ${YELLOW}Quick commands:${NC}"
echo -e "  ${CYAN}  chotu status${NC}                     # Check everything"
echo -e "  ${CYAN}  chotu index /path/to/project${NC}     # Index your project"
echo -e "  ${CYAN}  chotu ask 'add a health endpoint'${NC} # Ask CHOTU"
echo -e "  ${CYAN}  chotu serve${NC}                      # Start web dashboard"
echo ""
echo -e "  ${YELLOW}Dashboard:${NC}  ${CYAN}http://localhost:8000/dashboard${NC}"
echo ""
