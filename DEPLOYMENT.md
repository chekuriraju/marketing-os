# Marketing OS Chat Agent - Deployment Guide

## Overview
The Marketing OS Chat Agent provides a natural language interface for marketing tasks using SendGrid, Marketo, and database operations. This guide covers deployment to Render.

## Features Implemented
- ✅ Natural language interface for marketing tasks
- ✅ Intent recognition for common marketing operations
- ✅ Integration with SendGrid, Marketo, and Database tools
- ✅ Web-based chat interface
- ✅ Health checks and monitoring
- ✅ Deployment configuration for Render

## Local Testing
The chat agent is currently running locally at `http://localhost:4000/chat`

### Test Examples:
- "What can you do?" - Shows available intents
- "Show event statistics" - Retrieves email event stats from database
- "Find lead for user@example.com" - Look up lead information
- "Create lead for new@example.com" - Create new lead
- "Status check" - System health status
- "List all campaigns" - Retrieve marketing campaigns

## Render Deployment

### Prerequisites
- Render account (free tier available)
- Git repository with the marketing-os code
- Environment variables configured

### Step 1: Prepare for Deployment
1. Push your code to a Git repository (GitHub, GitLab, etc.)
2. Ensure the `render.yaml` file is in the root directory
3. Update environment variables in Render dashboard

### Step 2: Deploy to Render
1. Go to [render.com](https://render.com)
2. Click "New +" → "Web Service"
3. Connect your Git repository
4. Render will automatically detect the configuration from `render.yaml`
5. Configure environment variables:
   - `SENDGRID_API_KEY`: Your SendGrid API key
   - `SENDGRID_FROM_EMAIL`: Default sender email
   - `MARKETO_BASE_URL`: Your Marketo instance URL
   - `MARKETO_CLIENT_ID`: Marketo OAuth client ID
   - `MARKETO_CLIENT_SECRET`: Marketo OAuth client secret
   - `DATABASE_URL`: SQLite path or PostgreSQL connection string

### Step 3: Access Your Chat Agent
After deployment, your chat agent will be available at:
- `https://your-app-name.onrender.com/chat` - Web interface
- `https://your-app-name.onrender.com/chat/` - API endpoint
- `https://your-app-name.onrender.com/docs` - API documentation

### Render Configuration Details
The `render.yaml` file includes:
- Python 3.10 runtime
- Automatic database initialization
- Health checks at `/health/detailed`
- Environment variable generation for sensitive keys
- Auto-deployment on Git push

## Environment Variables

### Required for Full Functionality:
```bash
SENDGRID_API_KEY=your_sendgrid_api_key
SENDGRID_FROM_EMAIL=noreply@yourdomain.com
DATABASE_URL=postgresql://user:password@host:5432/marketing_os
```

### Production Database (Render PostgreSQL)
1. In Render dashboard → New → PostgreSQL → create a database named `marketing-os-db`
2. Copy the "Internal Database URL" from the database page
3. Set it as DATABASE_URL in the marketing-os web service environment variables
4. On first deploy, Alembic runs automatically via the lifespan handler

### Optional for Marketo Integration:
```bash
MARKETO_BASE_URL=https://your-instance.rest.marketo.com
MARKETO_CLIENT_ID=your_client_id
MARKETO_CLIENT_SECRET=your_client_secret
```

## API Usage

### Chat Endpoint
```bash
POST /chat/
Content-Type: application/json

{
  "message": "Show email statistics",
  "session_id": "optional-session-id"
}
```

### Response Format
```json
{
  "status": "success",
  "message": "Here are your email statistics:",
  "intent": "get_email_stats",
  "confidence": 0.9,
  "result": { /* task results */ },
  "raw_message": "Show email statistics"
}
```

## Supported Intents

### SendGrid Operations:
- Send email: "Send email to user@example.com with subject Welcome"
- Get email stats: "Show email statistics"
- Get email activity: "Show email activity"

### Marketo Operations:
- Get lead: "Find lead for user@example.com"
- Create lead: "Create lead for new@example.com"
- Get campaigns: "List all campaigns"

### Database Operations:
- Get events: "Show email events"
- Get event stats: "Show event statistics"

### System Operations:
- Help: "What can you do?"
- Status: "Status check" or "How are you?"

## Troubleshooting

### Common Issues:
1. **SendGrid API Errors**: Verify your API key is valid
2. **Database Issues**: Check DATABASE_URL configuration
3. **Marketo Errors**: Ensure Marketo credentials are correct
4. **Intent Recognition**: Check pattern matching in logs

### Health Check:
```bash
curl https://your-app-name.onrender.com/health/detailed
```

## Rollback Procedure

### Via Git (recommended)
```bash
# Find the last good commit
git log --oneline -10
# Revert the bad commit (creates a new revert commit, safe for CI)
git revert <bad-commit-sha> --no-edit
git push origin main
# Render auto-deploys the revert within ~2-3 minutes
```

### Via Render Dashboard
1. Go to https://dashboard.render.com
2. Navigate to your service → "Deploys" tab
3. Find the last successful deploy
4. Click "..." → "Rollback to this deploy"

### Health Check After Rollback
```bash
curl https://marketing-chat-ui.onrender.com/health/detailed | python3 -m json.tool
```

### Deploy History
All deployments are visible in the Render dashboard under "Deploys". Each deploy links to the Git commit SHA. For a full change history, see CHANGELOG.md.

## Next Steps

### Phase 2 Enhancements:
- Enhanced natural language understanding
- Multi-step workflow orchestration
- Proactive suggestions and recommendations
- Session context and conversation memory

### Production Considerations:
- Switch from SQLite to PostgreSQL for production
- Implement proper authentication and rate limiting
- Add logging and monitoring
- Set up backup and disaster recovery

## Support
For issues or questions, check the project documentation or create an issue in the repository.