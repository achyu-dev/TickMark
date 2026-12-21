#!/bin/bash

# Colors for output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
PURPLE='\033[0;35m'
NC='\033[0m'
FRONTEND_DIR="$REPO_ROOT/frontend"

print_error() {
    echo -e "${RED}✗${NC} $1"
}

print_success() {
    echo -e "${GREEN}✓${NC} $1"
}

print_warning() {
    echo -e "${YELLOW}⚠${NC} $1"
}

print_info() {
    echo -e "${BLUE}ℹ${NC} $1"
}

print_action() {
    echo -e "${PURPLE}🔄${NC} $1"
}

# Check branch naming convention
check_branch_name() {
    local branch=$(git rev-parse --abbrev-ref HEAD)
    local branch_regex="^[a-zA-Z0-9_-]+\/[a-zA-Z0-9_-]+$|^(main|dev|develop)$"

    print_action "Checking branch name: $branch"

    if [[ $branch =~ $branch_regex ]]; then
        print_success "Branch name follows convention"
        return 0
    else
        print_warning "Branch name '$branch' doesn't follow convention ((discord-username)/feature-description)"
        print_info "Expected format: (discord-username)/feature-description or (discord-username)/bugfix-description"
        return 0  # Warning only, don't block
    fi
}

# Run type check, lint, format, knip
run_quality_checks() {
    print_action "Running quality checks..."

    cd "$REPO_ROOT/frontend" || exit 1

    print_info "Running TypeScript type check..."
    if ! pnpm type-check; then
        print_error "TypeScript type check failed"
        return 1
    fi
    print_success "TypeScript type check passed"

    print_info "Running ESLint..."
    if ! pnpm lint:fix; then
        print_error "ESLint check failed"
        return 1
    fi
    print_success "ESLint check passed"

    print_info "Running code formatting..."
    if ! pnpm format; then
        print_error "Code formatting failed"
        return 1
    fi
    print_success "Code formatting check passed"

    print_info "Running Knip..."
    if ! pnpm knip; then
        print_error "Knip found issues"
    else
        print_success "Knip check passed"
    fi

    cd "$REPO_ROOT" || exit 1
    return 0
}

# Install dependencies from package.json
maybe_install_packages() {
    if pnpm --dir "$FRONTEND_DIR" install; then
        print_success "Dependencies installed successfully"
    else
        print_error "Failed to install dependencies"
        return 1
    fi
    return 0
}

# Validate commit message
validate_commit_message() {
    local commit_msg="$1"
    local commit_regex='^(feat|fix|docs|style|refactor|test|chore|perf|ci|build|revert): .{1,50}'

    print_action "Validating commit message..."

    # Check minimum length
    if [ ${#commit_msg} -lt 10 ]; then
        print_error "Commit message must be at least 10 characters long"
        return 1
    fi

    # Check format (warning only)
    if [[ ! $commit_msg =~ $commit_regex ]]; then
        print_warning "Commit message doesn't follow conventional format"
        print_info "Expected: 'type: description' where type is one of:"
        print_info "feat, fix, docs, style, refactor, test, chore, perf, ci, build, revert"
        print_info "Example: 'feat: add user authentication'"
    else
        print_success "Commit message follows conventional format"
    fi

    return 0
}
