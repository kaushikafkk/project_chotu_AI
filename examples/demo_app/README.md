# DevMind Demo App

A simple intentionally-incomplete REST API for testing DevMind.

## Try these commands

```bash
# First, index this demo app
devmind index examples/demo_app/

# Ask DevMind to improve it
devmind ask "add email validation to the create_user endpoint"
devmind ask "add a /health endpoint to the API"
devmind ask "add error handling for missing fields in POST /users"

# Generate tests
devmind ask "write pytest tests for UserService" -a tester

# Plan a feature
devmind plan "add JWT authentication to this API"

# Debug a bug (the PostService has a missing author check)
devmind debug "KeyError when creating a post with non-existent author_id"

# Refactor
devmind ask "refactor UserService to use a proper repository pattern" -a refactor
```
