#!/bin/bash

##############################################################################
# LLM Response Consistency Evaluation - Start Script
# Author: Ahmed Hossam
#
# This script does EVERYTHING:
# - Checks if setup is needed
# - Creates virtual environment if missing
# - Installs dependencies
# - Loads configuration
# - Runs evaluation
#
# Usage:
#   ./start.sh                    # Setup + Run evaluation
#   ./start.sh --chat-model gpt-4 # Use specific model
#   ./start.sh --help             # Show help
##############################################################################

set -e  # Exit on error

# Colors for output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
CYAN='\033[0;36m'
BOLD='\033[1m'
NC='\033[0m' # No Color

# Script directory
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
cd "$SCRIPT_DIR"

# Configuration
VENV_DIR="venv"
ENV_FILE=".env"
ENV_EXAMPLE="config/openai_config_example.env"

##############################################################################
# Helper Functions
##############################################################################

print_banner() {
    echo ""
    echo -e "${CYAN}╔════════════════════════════════════════════════════════════════╗${NC}"
    echo -e "${CYAN}║${NC}  ${BOLD}LLM Response Consistency Evaluation${NC}                      ${CYAN}║${NC}"
    echo -e "${CYAN}╚════════════════════════════════════════════════════════════════╝${NC}"
    echo ""
}

print_header() {
    echo ""
    echo -e "${BLUE}▶${NC} ${BOLD}$1${NC}"
    echo -e "${BLUE}━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━${NC}"
}

print_success() {
    echo -e "  ${GREEN}✓${NC} $1"
}

print_warning() {
    echo -e "  ${YELLOW}⚠${NC} $1"
}

print_error() {
    echo -e "  ${RED}✗${NC} $1"
}

print_info() {
    echo -e "  ${BLUE}→${NC} $1"
}

print_step() {
    echo -e "${CYAN}[$1/$2]${NC} $3"
}

##############################################################################
# Show Help
##############################################################################

show_help() {
    cat << EOF
${BOLD}start.sh - One-Command Setup & Run${NC}

This script automatically:
  1. Checks if setup is needed
  2. Creates virtual environment (if missing)
  3. Installs dependencies (if missing)
  4. Creates .env file (if missing) - ${YELLOW}you'll need to add API key${NC}
  5. Runs the evaluation with token-based similarity

${BOLD}Usage:${NC}
  ./start.sh [OPTIONS]

${BOLD}Options:${NC}
  --chat-model MODEL           OpenAI chat model (default: gpt-3.5-turbo)
  --temperature TEMP           Temperature for LLM (default: 0.0)
  --test-cases FILE            Path to test cases JSON
  --output FILE                Path to output results
  --force-setup                Force re-setup even if venv exists
  --help                       Show this help message

${BOLD}Examples:${NC}
  ./start.sh                                    # Setup + Run
  ./start.sh --chat-model gpt-4                # Use GPT-4
  ./start.sh --chat-model gpt-4o-mini          # Fast & cheap
  ./start.sh --force-setup                     # Force complete re-setup

${BOLD}First Time:${NC}
  If .env file doesn't exist, the script will create it.
  You'll need to edit it and add your OpenAI API key:
  
  ${CYAN}nano .env${NC}  or  ${CYAN}vim .env${NC}
  
  Then run ${GREEN}./start.sh${NC} again.

${BOLD}Note:${NC}
  Uses token-based (Jaccard) similarity for consistency measurement.
  Perfect for structured outputs with exact match and regex validation.

${BOLD}Get API Key:${NC}
  https://platform.openai.com/api-keys

EOF
}

##############################################################################
# Check Python
##############################################################################

check_python() {
    if command -v python3 &> /dev/null; then
        PYTHON_CMD="python3"
    elif command -v python &> /dev/null; then
        PYTHON_CMD="python"
    else
        print_error "Python not found. Please install Python 3.12+"
        exit 1
    fi
    
    PY_VERSION=$($PYTHON_CMD --version 2>&1 | awk '{print $2}')
    print_success "Python $PY_VERSION"
}

##############################################################################
# Setup Virtual Environment
##############################################################################

setup_venv() {
    if [ -d "$VENV_DIR" ] && [ "$FORCE_SETUP" != "true" ]; then
        print_info "Virtual environment already exists"
        return 0
    fi
    
    if [ "$FORCE_SETUP" = "true" ] && [ -d "$VENV_DIR" ]; then
        print_info "Removing existing virtual environment..."
        rm -rf "$VENV_DIR"
    fi
    
    print_info "Creating virtual environment..."
    $PYTHON_CMD -m venv "$VENV_DIR"
    print_success "Virtual environment created"
}

##############################################################################
# Install Dependencies
##############################################################################

install_dependencies() {
    print_info "Activating virtual environment..."
    source "$VENV_DIR/bin/activate"
    
    # Check if dependencies need installation
    if python -c "import openai" 2>/dev/null; then
        if [ "$FORCE_SETUP" != "true" ]; then
            print_info "Dependencies already installed"
            return 0
        fi
    fi
    
    print_info "Upgrading pip..."
    pip install --upgrade pip --quiet
    
    print_info "Installing dependencies..."
    pip install -r requirements.txt --quiet
    print_success "Dependencies installed"
}

##############################################################################
# Setup Configuration
##############################################################################

setup_config() {
    if [ -f "$ENV_FILE" ]; then
        print_success "Configuration file exists: $ENV_FILE"
        return 0
    fi
    
    if [ -f "$ENV_EXAMPLE" ]; then
        print_info "Creating .env file from template..."
        cp "$ENV_EXAMPLE" "$ENV_FILE"
        print_warning ".env file created - YOU MUST ADD YOUR API KEY!"
        echo ""
        echo -e "  ${YELLOW}→${NC} Edit the file: ${CYAN}nano .env${NC}"
        echo -e "  ${YELLOW}→${NC} Add your API key: ${CYAN}OPENAI_API_KEY=sk-...${NC}"
        echo -e "  ${YELLOW}→${NC} Get API key: ${CYAN}https://platform.openai.com/api-keys${NC}"
        echo -e "  ${YELLOW}→${NC} Then run: ${GREEN}./start.sh --use-embeddings${NC}"
        echo ""
        exit 0
    else
        print_error "Template file not found: $ENV_EXAMPLE"
        exit 1
    fi
}

##############################################################################
# Load Environment
##############################################################################

load_env() {
    if [ -f "$ENV_FILE" ]; then
        print_info "Loading environment variables..."
        set -a
        source "$ENV_FILE"
        set +a
        print_success "Environment loaded"
    fi
    
    if [ -z "$OPENAI_API_KEY" ]; then
        print_error "OPENAI_API_KEY not set!"
        echo ""
        echo -e "  ${YELLOW}Please add your API key to .env file:${NC}"
        echo -e "  ${CYAN}nano .env${NC}"
        echo ""
        echo -e "  ${YELLOW}Or export it:${NC}"
        echo -e "  ${CYAN}export OPENAI_API_KEY='your-key'${NC}"
        echo ""
        echo -e "  ${YELLOW}Get API key:${NC}"
        echo -e "  ${CYAN}https://platform.openai.com/api-keys${NC}"
        echo ""
        exit 1
    fi
}

##############################################################################
# Run Evaluation
##############################################################################

run_evaluation() {
    print_info "Starting evaluation..."
    echo ""
    
    # Activate venv
    source "$VENV_DIR/bin/activate"
    
    # Run with all passed arguments
    python run_evaluation.py "$@"
    
    EXIT_CODE=$?
    
    echo ""
    if [ $EXIT_CODE -eq 0 ]; then
        echo -e "${GREEN}╔════════════════════════════════════════════════════════════════╗${NC}"
        echo -e "${GREEN}║${NC}  ${BOLD}✓ Evaluation Completed Successfully!${NC}                       ${GREEN}║${NC}"
        echo -e "${GREEN}╚════════════════════════════════════════════════════════════════╝${NC}"
        echo ""
        print_info "Results saved to: ${CYAN}results/evaluation_results.json${NC}"
        print_info "View results: ${CYAN}cat results/evaluation_results.json | jq${NC}"
    else
        echo -e "${RED}╔════════════════════════════════════════════════════════════════╗${NC}"
        echo -e "${RED}║${NC}  ${BOLD}✗ Evaluation Failed!${NC}                                       ${RED}║${NC}"
        echo -e "${RED}╚════════════════════════════════════════════════════════════════╝${NC}"
        exit $EXIT_CODE
    fi
}

##############################################################################
# Main
##############################################################################

main() {
    # Parse arguments
    FORCE_SETUP=false
    EVAL_ARGS=()
    
    for arg in "$@"; do
        if [[ "$arg" == "--help" ]] || [[ "$arg" == "-h" ]]; then
            show_help
            exit 0
        elif [[ "$arg" == "--force-setup" ]]; then
            FORCE_SETUP=true
        else
            EVAL_ARGS+=("$arg")
        fi
    done
    
    # Show banner
    print_banner
    
    # Setup phase
    print_header "Setup Phase"
    
    print_step "1" "5" "Checking Python..."
    check_python
    
    print_step "2" "5" "Setting up virtual environment..."
    setup_venv
    
    print_step "3" "5" "Installing dependencies..."
    install_dependencies
    
    print_step "4" "5" "Setting up configuration..."
    setup_config
    
    print_step "5" "5" "Loading environment..."
    load_env
    
    print_success "Setup complete!"
    
    # Run phase
    print_header "Evaluation Phase"
    
    # Show configuration
    echo ""
    print_info "Configuration:"
    echo -e "    ${CYAN}Chat Model:${NC}  ${OPENAI_CHAT_MODEL:-gpt-3.5-turbo}"
    echo -e "    ${CYAN}Similarity:${NC}  Token-based (Jaccard)"
    if [ ${#EVAL_ARGS[@]} -gt 0 ]; then
        echo -e "    ${CYAN}Arguments:${NC}   ${EVAL_ARGS[*]}"
    fi
    echo ""
    
    # Run evaluation
    run_evaluation "${EVAL_ARGS[@]}"
    
    # Final message
    echo ""
    print_info "To run again: ${GREEN}./start.sh${NC}"
    echo ""
}

# Run main with all arguments
main "$@"
