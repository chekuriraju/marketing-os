# Monitoring with GlitchTip

GlitchTip serves as an open-source, lightweight, self-hosted replacement for the Sentry backend while remaining 100% Sentry API compatible.

## Overview

Instead of relying on a paid Sentry.io cloud subscription or deploying Sentry's heavy self-hosted infrastructure (which requires Kafka, ClickHouse, Snuba, Relay, etc.), GlitchTip runs as a lightweight service directly in your Docker setup.

## How GlitchTip Works with Sentry in marketing-os

### Architecture Overview

GlitchTip requires three main components:

1. **PostgreSQL Database** - Stores user accounts, projects, events, and monitoring data
2. **Valkey (Redis-compatible)** - Handles caching, rate limiting, and background job queues
3. **GlitchTip Web Application** - The main Django application that provides the Sentry-compatible API

### 1. Drop-In Replacement for Sentry Backend

GlitchTip is configured in `docker-compose.yml` (lines 4-29) as a lightweight service that replaces the heavy Sentry infrastructure:

```yaml
glitchtip-db:
  image: postgres:15-alpine
  container_name: glitchtip-db
  environment:
    POSTGRES_DB: glitchtip
    POSTGRES_USER: postgres
    POSTGRES_PASSWORD: glitchtippassword
  volumes:
    - glitchtip-db-data:/var/lib/postgresql/data
  restart: unless-stopped

glitchtip-redis:
  image: valkey/valkey:latest
  container_name: glitchtip-redis
  restart: unless-stopped

glitchtip:
  image: glitchtip/glitchtip:latest
  container_name: glitchtip-web
  ports:
    - "8000:8000"
  environment:
    DATABASE_URL: postgres://postgres:glitchtippassword@glitchtip-db:5432/glitchtip
    SECRET_KEY: "change_this_to_a_random_secret_key_in_production"
    ENABLE_USER_REGISTRATION: "true"
    PORT: 8000
    REDIS_URL: redis://glitchtip-redis:6379/0
  depends_on:
    - glitchtip-db
    - glitchtip-redis
  restart: unless-stopped
```

### 2. Zero Code Changes Needed

Your Python app uses the official `sentry-sdk` package in `server.py` (lines 33-54). Because GlitchTip accepts the exact same API payloads as Sentry, you simply set `SENTRY_DSN` to your GlitchTip project endpoint:

```python
# Setup Sentry Application Monitoring
sentry_dsn = os.environ.get("SENTRY_DSN")
if sentry_dsn:
    import sentry_sdk
    from sentry_sdk.integrations.fastapi import FastApiIntegration
    from sentry_sdk.integrations.starlette import StarletteIntegration
    from sentry_sdk.integrations.sqlalchemy import SqlalchemyIntegration

    sentry_sdk.init(
        dsn=sentry_dsn,
        environment=os.environ.get("APP_ENV", "development"),
        traces_sample_rate=float(os.environ.get("SENTRY_TRACES_SAMPLE_RATE", "1.0")),
        profiles_sample_rate=float(os.environ.get("SENTRY_PROFILES_SAMPLE_RATE", "1.0")),
        send_default_pii=False,  # Do not send Personally Identifiable Information (IPs, cookies, headers)
        integrations=[
            StarletteIntegration(transaction_style="endpoint"),
            FastApiIntegration(at_exit=True),
            SqlalchemyIntegration(),
        ],
    )
```

When your app throws an unhandled exception or logs performance data, `sentry-sdk` sends it directly to GlitchTip without any modifications to your application code.

### 3. What GlitchTip Captures & Provides

- **Exception & Error Tracking**: Captures full Python stack traces, HTTP request headers, request parameters, and local variables
- **Performance Tracing**: Monitors API request latency, FastAPI router execution times, and SQL queries via SqlalchemyIntegration
- **Release & Commit Tracking**: Compatible with sentry-cli used in your CI/CD pipelines (`.github/workflows/ci.yml` & `.gitlab-ci.yml`)
- **Alerting & Notifications**: Integrates with Email, Slack, Webhooks, Teams, and Matrix
- **Uptime Monitoring**: Includes built-in website/HTTP ping health checks out of the box

## How to Test It in marketing-os

### 1. Start GlitchTip

```bash
cd marketing_os
docker-compose up -d glitchtip glitchtip-db glitchtip-redis
```

### 2. Run Database Migrations

GlitchTip requires database migrations to be run before first use:

```bash
# Create new migrations if needed
docker-compose exec glitchtip python manage.py makemigrations

# Apply all migrations
docker-compose exec glitchtip python manage.py migrate
```

### 3. Access GlitchTip Dashboard

Open GlitchTip at http://localhost:8000

### 4. Create Organization and Project

1. Sign up for a new account (registration is enabled by default)
2. Create an Organization (e.g., "marketing-os")
3. Create a Project within your organization
4. Copy the generated DSN from Project Settings > Client Keys / DSN

### 5. Configure Your Application

Set the SENTRY_DSN environment variable with your GlitchTip project endpoint:

```bash
export SENTRY_DSN="http://<key>@localhost:8000/<project_id>"
```

### 6. Start Your Application

```bash
uvicorn marketing_os.server:app --port 4000
```

### 7. Trigger Test Error

Access the built-in test route at http://localhost:4000/sentry-debug. This endpoint triggers an intentional division-by-zero error:

```python
@app.get("/sentry-debug", tags=["Monitoring"], summary="Trigger test error for Sentry")
async def trigger_sentry_error():
    """Trigger a division by zero error to test Sentry integration."""
    logger.info("Triggering intentional test exception for Sentry monitoring")
    division_by_zero = 1 / 0
```

The error will immediately appear in your GlitchTip dashboard with full stack trace and context.

## CI/CD Integration

### GitHub Actions (`.github/workflows/ci.yml`)

The workflow includes automatic Sentry release tracking:

```yaml
- name: Create Sentry Release & Upload Source Maps / Commit Info
  uses: getsentry/action-release@v1
  env:
    SENTRY_AUTH_TOKEN: ${{ secrets.SENTRY_AUTH_TOKEN }}
    SENTRY_ORG: ${{ secrets.SENTRY_ORG }}
    SENTRY_PROJECT: ${{ secrets.SENTRY_PROJECT }}
  with:
    environment: 'production'
    version: ${{ github.sha }}
```

### GitLab CI (`.gitlab-ci.yml`)

GitLab pipeline includes Sentry release creation:

```yaml
sentry_release_job:
  stage: sentry_release
  image: getsentry/sentry-cli:latest
  only:
    - main
    - master
  script:
    - sentry-cli releases new -p $SENTRY_PROJECT $CI_COMMIT_SHA
    - sentry-cli releases set-commits --auto $CI_COMMIT_SHA
    - sentry-cli releases finalize $CI_COMMIT_SHA
```

## Configuration Options

### Environment Variables

- `SENTRY_DSN`: Your GlitchTip project DSN (required for monitoring)
- `SENTRY_TRACES_SAMPLE_RATE`: Sampling rate for performance tracing (default: 1.0)
- `SENTRY_PROFILES_SAMPLE_RATE`: Sampling rate for profiling (default: 1.0)
- `APP_ENV`: Environment name (development, staging, production)

### Sampling Rates

For production environments, consider reducing sampling rates to manage costs and storage:

```bash
export SENTRY_TRACES_SAMPLE_RATE=0.1  # 10% of transactions
export SENTRY_PROFILES_SAMPLE_RATE=0.05  # 5% of profiles
```

## Production Deployment

### Security Considerations

1. **Change the SECRET_KEY**: Update the default secret key in docker-compose.yml before production deployment
2. **Disable User Registration**: Set `ENABLE_USER_REGISTRATION: "false"` once initial setup is complete
3. **Use HTTPS**: Configure SSL/TLS for production deployments
4. **Database Security**: Use strong PostgreSQL passwords and restrict network access

### Scaling Considerations

- **Database**: For high-volume applications, consider using a managed PostgreSQL service
- **Storage**: Monitor disk usage for the `glitchtip-db-data` volume
- **Backup**: Implement regular PostgreSQL backups

### Docker Compose Production

```bash
# Start all services including GlitchTip
docker-compose up -d

# View logs
docker-compose logs -f glitchtip

# Stop services
docker-compose down
```

## Troubleshooting

### GlitchTip Won't Start

```bash
# Check container logs
docker-compose logs glitchtip

# Verify database connectivity
docker-compose exec glitchtip-db psql -U postgres -d glitchtip -c "SELECT 1"

# Check Valkey connectivity
docker-compose exec glitchtip-redis redis-cli ping
```

### Registration Fails with 500 Error

If you get a 500 error during registration, it's likely due to missing database migrations:

```bash
# Run database migrations
docker-compose exec glitchtip python manage.py makemigrations
docker-compose exec glitchtip python manage.py migrate

# Restart GlitchTip
docker-compose restart glitchtip
```

### Events Not Appearing in Dashboard

1. Verify SENTRY_DSN is correctly set
2. Check application logs for Sentry initialization
3. Test with the `/sentry-debug` endpoint
4. Verify network connectivity between app and GlitchTip containers

### Performance Issues

1. Reduce sampling rates for traces and profiles
2. Check PostgreSQL performance
3. Monitor Docker resource usage

## Additional Features

### Uptime Monitoring

GlitchTip includes built-in uptime monitoring:

1. Navigate to your project in GlitchTip
2. Go to Settings > Uptime Monitors
3. Add HTTP endpoints to monitor
4. Configure alert thresholds and notifications

### Alerting Configuration

Set up notifications for critical issues:

1. Go to Project Settings > Alerts
2. Configure notification channels (Email, Slack, Webhooks, etc.)
3. Set alert conditions and severity levels
4. Define escalation rules if needed

## Migration from Sentry

If migrating from Sentry.io:

1. Export your existing Sentry configuration
2. Create matching projects in GlitchTip
3. Update DSNs in your applications
4. Import historical data if needed (GlitchTip has import tools)
5. Update CI/CD pipelines to point to GlitchTip

## Resources

- [GlitchTip Documentation](https://glitchtip.com/documentation)
- [Sentry SDK Documentation](https://docs.sentry.io/platforms/python/)
- [Docker Compose Reference](https://docs.docker.com/compose/)

## Support

For issues specific to marketing-os integration:
- Check the application logs: `docker-compose logs app`
- Verify GlitchTip status: `docker-compose ps`
- Test connectivity: `curl http://localhost:8000/health/`