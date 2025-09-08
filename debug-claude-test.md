# Debug Claude Code Issues Test

This PR is specifically designed to debug why Claude Code is not commenting on pull requests.

## Debug Features Added:

### 1. **Separate Debug Job**
- `debug-event` job runs on ALL events to show exactly what GitHub is sending
- Shows event details, PR context, and comment analysis

### 2. **Comprehensive Logging** 
- Pre-Claude Code environment debugging
- File system state analysis
- Git repository status
- Post-Claude Code status checking

### 3. **Minimal Claude Code Configuration**
- Stripped down to bare minimum parameters
- Using `mode: agent` instead of complex prompt configurations
- Removed potentially problematic custom arguments

### 4. **Enhanced Permissions**
- Added `actions: read` and `checks: read` permissions
- Comprehensive permission set for debugging

## Expected Debug Output:

1. **On PR Creation**: Should show pull_request event details
2. **On @claude Comment**: Should show issue_comment event analysis
3. **Claude Code Execution**: Should show if the action runs and completes
4. **Environment State**: Should reveal any missing context or permissions

## Test Plan:

1. ✅ Create this PR (triggers pull_request event)
2. 🔍 Check debug-event job output 
3. 🔍 Check claude-code-review job execution
4. ➡️ Add `@claude please analyze this debug test` comment
5. 🔍 Verify issue_comment event triggers new workflow run
6. 📝 Analyze all logs to identify the root cause

This systematic approach should finally reveal why Claude Code workflows complete successfully but don't post review comments.