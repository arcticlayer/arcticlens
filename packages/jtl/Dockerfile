FROM python:3.14-slim

COPY --from=ghcr.io/astral-sh/uv:latest /uv /usr/local/bin/uv

WORKDIR /app

# Copy core and jtl packages
COPY packages/core/ packages/core/
COPY packages/jtl/ packages/jtl/

# Install both packages
RUN uv pip install --system packages/core/ packages/jtl/

# Create logs directory
RUN mkdir -p /app/logs

WORKDIR /data

ENTRYPOINT ["arcticlens-jtl"]
CMD ["--help"]
