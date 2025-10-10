# AWS Modernization Plan for DeepenClient

**Generated**: 2025-10-10
**Target**: Production-ready AWS architecture with Amazon Bedrock

## Executive Summary

This plan outlines a comprehensive AWS modernization strategy for the DeepenClient AI Pre-Sales Engineering agent system. The migration will transform the current OpenAI-based architecture into a fully AWS-native solution leveraging Amazon Bedrock for LLM capabilities.

**Key Migration Objectives**:
- 🎯 Replace OpenAI GPT-5 → Amazon Bedrock (Claude 3.5 Sonnet/Opus)
- 🚀 Modernize infrastructure for scalability and cost-efficiency
- 🔒 Enhance security with AWS-native authentication and encryption
- 📊 Improve observability and monitoring
- 💰 Optimize costs with serverless and managed services

---

## Architecture Options

### Option 1: Serverless Architecture (RECOMMENDED)

**Best for**: Cost optimization, variable workload, rapid deployment

```
┌─────────────────────────────────────────────────────────────┐
│                     Frontend Layer                          │
│  S3 + CloudFront (React/Vite) + Route 53                   │
└─────────────────────────────────────────────────────────────┘
                            │
                            ▼
┌─────────────────────────────────────────────────────────────┐
│                  API Gateway (REST/HTTP API)                │
│              + AWS WAF + API Keys/Usage Plans               │
└─────────────────────────────────────────────────────────────┘
                            │
                            ▼
┌─────────────────────────────────────────────────────────────┐
│                  AWS Lambda (Container)                     │
│  • FastAPI + Mangum adapter                                 │
│  • Python 3.11+ runtime                                     │
│  • 512 MB - 3 GB memory                                     │
│  • 30s - 900s timeout (configurable)                        │
└─────────────────────────────────────────────────────────────┘
                            │
              ┌─────────────┼─────────────┐
              ▼             ▼             ▼
┌──────────────────┐ ┌─────────────┐ ┌──────────────┐
│ Amazon Bedrock   │ │  RDS        │ │  DynamoDB    │
│ • Claude 3.5     │ │ PostgreSQL  │ │ • Sessions   │
│ • Guardrails     │ │ • pgvector  │ │ • Cache      │
│ • Agent Runtime  │ │ • Meetings  │ │              │
└──────────────────┘ └─────────────┘ └──────────────┘
              │             │             │
              └─────────────┼─────────────┘
                            ▼
              ┌──────────────────────────┐
              │ Supporting Services      │
              │ • Cognito (Auth)         │
              │ • Secrets Manager        │
              │ • CloudWatch (Logs)      │
              │ • X-Ray (Tracing)        │
              │ • S3 (Research Data)     │
              │ • EventBridge (Async)    │
              └──────────────────────────┘
```

**Pros**:
- ✅ Pay-per-use (no idle costs)
- ✅ Auto-scaling (0 → 1000+ concurrent executions)
- ✅ 50% savings with Lambda Savings Plans
- ✅ Minimal ops overhead
- ✅ Fast deployment (<15 min)

**Cons**:
- ⚠️ Cold start latency (mitigated with Provisioned Concurrency)
- ⚠️ 15-minute max execution time
- ⚠️ Complex debugging for distributed systems

**Cost Estimate** (monthly, medium usage):
- Lambda: $50-150 (1M requests, 512MB, 10s avg)
- API Gateway: $30-70 (1M requests)
- Bedrock: $200-500 (Claude 3.5 Sonnet, ~10M tokens)
- RDS: $100-200 (db.t4g.micro with pgvector)
- CloudFront + S3: $20-50
- **Total**: ~$400-970/month

---

### Option 2: Container Architecture (ECS Fargate)

**Best for**: Long-running processes, complex dependencies, predictable workload

```
┌─────────────────────────────────────────────────────────────┐
│                     Frontend Layer                          │
│  S3 + CloudFront (React/Vite) + Route 53                   │
└─────────────────────────────────────────────────────────────┘
                            │
                            ▼
┌─────────────────────────────────────────────────────────────┐
│         Application Load Balancer (ALB)                     │
│  • Health checks • SSL/TLS termination • WAF               │
└─────────────────────────────────────────────────────────────┘
                            │
                            ▼
┌─────────────────────────────────────────────────────────────┐
│              ECS Fargate (Auto-scaling)                     │
│  ┌──────────────────────────────────────────────┐          │
│  │  Task Definition (FastAPI Container)         │          │
│  │  • 1 vCPU, 2 GB RAM (baseline)              │          │
│  │  • 2-10 tasks (auto-scaled)                 │          │
│  │  • AWS Graviton2 (ARM64) for cost savings   │          │
│  └──────────────────────────────────────────────┘          │
└─────────────────────────────────────────────────────────────┘
                            │
              ┌─────────────┼─────────────┐
              ▼             ▼             ▼
      [Same services as Option 1]
```

**Pros**:
- ✅ No execution time limits
- ✅ Consistent performance (no cold starts)
- ✅ Better for WebSocket/streaming
- ✅ GPU support for future ML workloads
- ✅ 50% savings with Fargate Savings Plans

**Cons**:
- ⚠️ Higher baseline cost (always running)
- ⚠️ More complex CI/CD setup
- ⚠️ Requires container expertise

**Cost Estimate** (monthly, 2 tasks 24/7):
- Fargate: $100-200 (2 tasks, 1vCPU/2GB)
- ALB: $20-30
- Bedrock: $200-500
- RDS: $100-200
- CloudFront + S3: $20-50
- **Total**: ~$440-980/month

---

## Component Migration Details

### 1. LLM Migration: OpenAI → Amazon Bedrock

**Current State**:
```python
from langchain_openai import ChatOpenAI

llm = ChatOpenAI(
    model="gpt-5",
    temperature=0,
    response_format={"type": "json_object"}
)
```

**Target State** (langchain-aws):
```python
from langchain_aws import ChatBedrockConverse

llm = ChatBedrockConverse(
    model="anthropic.claude-3-5-sonnet-20241022-v2:0",
    temperature=0,
    region_name="us-east-1",
    # Enhanced capabilities
    additional_model_request_fields={
        "thinking": {  # Extended Thinking support
            "type": "enabled",
            "budget_tokens": 5000
        }
    }
)

# For structured outputs (replaces response_format)
from langchain_core.output_parsers import JsonOutputParser
parser = JsonOutputParser()
chain = llm | parser
```

**Available Models** (as of 2025):
- `anthropic.claude-3-5-sonnet-20241022-v2:0` - Best balance (RECOMMENDED)
- `anthropic.claude-3-5-opus-20250514-v1:0` - Most capable, higher cost
- `anthropic.claude-3-5-haiku-20250514-v1:0` - Fastest, cost-effective

**Key Changes**:
1. Replace `langchain-openai` → `langchain-aws`
2. Update model identifiers to Bedrock format
3. Configure AWS credentials via IAM roles (not API keys)
4. Implement JSON parsing with `JsonOutputParser` or Bedrock Converse API
5. Add Bedrock Guardrails for content safety

**Benefits**:
- 🔒 Data never leaves AWS (compliance)
- 💰 30% cost reduction with Intelligent Prompt Routing
- 🛡️ Built-in Guardrails (88% harmful content blocking)
- 🚀 Extended Thinking for complex reasoning
- 📊 Native CloudWatch integration

---

### 2. Database Migration: SQLite → Amazon RDS PostgreSQL

**Why PostgreSQL over DynamoDB**:
- ✅ **pgvector extension** for embedding storage (future RAG capabilities)
- ✅ Relational data model matches current schema (Users → Clients → Meetings)
- ✅ Transaction support for data consistency
- ✅ Easier migration path from SQLite
- ✅ Full-text search + hybrid search capabilities

**Migration Strategy**:

**Step 1**: Schema Migration
```sql
-- Enable pgvector extension
CREATE EXTENSION IF NOT EXISTS vector;

-- Migrate existing tables with minimal changes
CREATE TABLE users (
    id SERIAL PRIMARY KEY,
    email VARCHAR(255) UNIQUE NOT NULL,
    password_hash VARCHAR(255) NOT NULL,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE clients (
    id SERIAL PRIMARY KEY,
    user_id INTEGER REFERENCES users(id) ON DELETE CASCADE,
    company_name VARCHAR(255) NOT NULL,
    industry VARCHAR(100),
    location VARCHAR(100),
    -- Future: Add vector embeddings for semantic search
    description_embedding vector(1536),
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- Add vector indexes for fast similarity search
CREATE INDEX ON clients USING ivfflat (description_embedding vector_cosine_ops);
```

**Step 2**: Data Migration Script
```python
import sqlite3
import psycopg2
from contextlib import closing

def migrate_sqlite_to_postgres():
    # Export from SQLite
    sqlite_conn = sqlite3.connect('database/deepenclient.db')
    sqlite_conn.row_factory = sqlite3.Row

    # Import to RDS PostgreSQL
    pg_conn = psycopg2.connect(
        host=os.environ['RDS_HOSTNAME'],
        database=os.environ['RDS_DB_NAME'],
        user=os.environ['RDS_USERNAME'],
        password=os.environ['RDS_PASSWORD']
    )

    with closing(sqlite_conn), closing(pg_conn):
        # Migrate users
        users = sqlite_conn.execute("SELECT * FROM users").fetchall()
        with pg_conn.cursor() as cur:
            for user in users:
                cur.execute("""
                    INSERT INTO users (email, password_hash, created_at)
                    VALUES (%s, %s, %s)
                    ON CONFLICT (email) DO NOTHING
                """, (user['email'], user['password_hash'], user['created_at']))

        pg_conn.commit()
```

**RDS Configuration**:
```yaml
Instance Class: db.t4g.micro (2 vCPU, 1 GB RAM) - $15/month
Storage: 20 GB GP3 SSD (extendable)
Multi-AZ: No (enable for production high availability)
Backup: 7-day automated backups
Encryption: At rest + in transit (TLS)
```

**Future Enhancement** (Phase 4 - Semantic Search):
```python
# Generate embeddings with Bedrock
from langchain_aws import BedrockEmbeddings

embeddings = BedrockEmbeddings(
    model_id="amazon.titan-embed-text-v2:0"
)

# Store in PostgreSQL with pgvector
company_desc = "Samsung Electronics is a global leader in semiconductors..."
embedding = embeddings.embed_query(company_desc)

cursor.execute("""
    UPDATE clients
    SET description_embedding = %s
    WHERE id = %s
""", (embedding, client_id))

# Semantic search for similar companies
cursor.execute("""
    SELECT company_name,
           1 - (description_embedding <=> %s) as similarity
    FROM clients
    ORDER BY description_embedding <=> %s
    LIMIT 5
""", (query_embedding, query_embedding))
```

---

### 3. Authentication: JWT → AWS Cognito

**Why Cognito**:
- ✅ Managed Login UI (new 2025 feature - no custom UI needed)
- ✅ Advanced security (adaptive auth, compromised credential detection)
- ✅ Social login (Google, GitHub) without custom OAuth implementation
- ✅ MFA support out of the box
- ✅ Compliance ready (HIPAA, SOC, GDPR)

**Migration Steps**:

**Step 1**: Create Cognito User Pool
```bash
aws cognito-idp create-user-pool \
  --pool-name deepenclient-users \
  --auto-verified-attributes email \
  --mfa-configuration OPTIONAL \
  --account-recovery-setting RecoveryMechanisms=[{Priority=1,Name=verified_email}]
```

**Step 2**: Update FastAPI Backend
```python
from fastapi import Depends, HTTPException
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
import boto3
import jwt
from jwt import PyJWKClient

security = HTTPBearer()

# Initialize Cognito client
cognito_client = boto3.client('cognito-idp', region_name='us-east-1')

# JWT validation
jwks_url = f"https://cognito-idp.{region}.amazonaws.com/{user_pool_id}/.well-known/jwks.json"
jwks_client = PyJWKClient(jwks_url)

def verify_cognito_token(credentials: HTTPAuthorizationCredentials = Depends(security)):
    """Verify Cognito JWT token"""
    try:
        token = credentials.credentials
        signing_key = jwks_client.get_signing_key_from_jwt(token)

        data = jwt.decode(
            token,
            signing_key.key,
            algorithms=["RS256"],
            audience=cognito_app_client_id
        )
        return data
    except Exception as e:
        raise HTTPException(status_code=401, detail="Invalid authentication token")

# Protected endpoint example
@app.get("/api/clients")
async def get_clients(user_data = Depends(verify_cognito_token)):
    user_email = user_data['email']
    # Query clients for this user
```

**Step 3**: Update React Frontend
```typescript
import { Amplify } from 'aws-amplify';
import { signIn, signOut, getCurrentUser } from 'aws-amplify/auth';

// Configure Amplify
Amplify.configure({
  Auth: {
    Cognito: {
      userPoolId: 'us-east-1_XXX',
      userPoolClientId: 'XXX',
      region: 'us-east-1'
    }
  }
});

// Sign in
const handleLogin = async (email: string, password: string) => {
  try {
    const { isSignedIn } = await signIn({ username: email, password });
    if (isSignedIn) {
      // Get JWT token
      const session = await fetchAuthSession();
      const token = session.tokens?.idToken?.toString();
      // Use token for API calls
    }
  } catch (error) {
    console.error('Login error:', error);
  }
};
```

**Data Migration**:
```python
# Migrate existing users to Cognito
import bcrypt

for user in existing_users:
    # Create Cognito user (admin operation)
    cognito_client.admin_create_user(
        UserPoolId=user_pool_id,
        Username=user['email'],
        UserAttributes=[
            {'Name': 'email', 'Value': user['email']},
            {'Name': 'email_verified', 'Value': 'true'}
        ],
        TemporaryPassword=generate_temp_password(),
        MessageAction='SUPPRESS'  # Don't send welcome email
    )

    # Users will reset password on first login
```

---

### 4. Frontend Deployment: Local Dev → S3 + CloudFront

**Current**: Vite dev server on localhost:3000
**Target**: Global CDN with edge caching

**Step 1**: Build Optimization
```json
// vite.config.ts
import { defineConfig } from 'vite'

export default defineConfig({
  build: {
    outDir: 'dist',
    sourcemap: false,
    minify: 'terser',
    rollupOptions: {
      output: {
        manualChunks: {
          'react-vendor': ['react', 'react-dom', 'react-router-dom'],
          'ui-vendor': ['lucide-react', 'react-hook-form'],
        }
      }
    }
  },
  define: {
    'process.env.VITE_API_URL': JSON.stringify(process.env.VITE_API_URL)
  }
})
```

**Step 2**: S3 + CloudFront Setup
```bash
# Build React app
cd web && npm run build

# Create S3 bucket for static hosting
aws s3 mb s3://deepenclient-web-prod
aws s3 sync dist/ s3://deepenclient-web-prod --delete

# Create CloudFront distribution
aws cloudfront create-distribution \
  --origin-domain-name deepenclient-web-prod.s3.amazonaws.com \
  --default-root-object index.html \
  --custom-error-responses \
    ErrorCode=404,ResponseCode=200,ResponsePagePath=/index.html
```

**Step 3**: Continuous Deployment (GitHub Actions)
```yaml
# .github/workflows/deploy-frontend.yml
name: Deploy Frontend

on:
  push:
    branches: [main]
    paths: ['web/**']

jobs:
  deploy:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v3

      - name: Setup Node.js
        uses: actions/setup-node@v3
        with:
          node-version: '20'

      - name: Install dependencies
        run: cd web && npm ci

      - name: Build
        run: cd web && npm run build
        env:
          VITE_API_URL: ${{ secrets.API_URL }}

      - name: Deploy to S3
        run: |
          aws s3 sync web/dist/ s3://deepenclient-web-prod --delete
          aws cloudfront create-invalidation --distribution-id ${{ secrets.CF_DISTRIBUTION_ID }} --paths "/*"
        env:
          AWS_ACCESS_KEY_ID: ${{ secrets.AWS_ACCESS_KEY_ID }}
          AWS_SECRET_ACCESS_KEY: ${{ secrets.AWS_SECRET_ACCESS_KEY }}
```

**Benefits**:
- 🌍 Global edge locations (CloudFront)
- ⚡ Sub-50ms latency worldwide
- 💰 $0.085/GB transfer (first 10 TB)
- 🔒 SSL/TLS certificate (free via ACM)
- 📊 Real User Monitoring (CloudWatch RUM)

---

### 5. API Deployment: FastAPI → Lambda Container

**Why Lambda Container over Zip**:
- ✅ Easier dependency management (requirements.txt)
- ✅ Larger deployment package (10 GB vs 250 MB)
- ✅ Faster iterative development
- ✅ Consistent with local development environment

**Deployment Steps**:

**Step 1**: Create Dockerfile
```dockerfile
# Dockerfile
FROM public.ecr.aws/lambda/python:3.11

# Copy requirements
COPY requirements.txt ${LAMBDA_TASK_ROOT}/
RUN pip install --no-cache-dir -r requirements.txt

# Copy application code
COPY agents/ ${LAMBDA_TASK_ROOT}/agents/
COPY utils/ ${LAMBDA_TASK_ROOT}/utils/
COPY database/ ${LAMBDA_TASK_ROOT}/database/
COPY api_server.py ${LAMBDA_TASK_ROOT}/
COPY config.py ${LAMBDA_TASK_ROOT}/

# Install Mangum for Lambda integration
RUN pip install mangum

# Lambda handler
CMD ["api_server.handler"]
```

**Step 2**: Update api_server.py
```python
from fastapi import FastAPI
from mangum import Mangum

app = FastAPI()

# ... existing routes ...

# Lambda handler
handler = Mangum(app, lifespan="off")
```

**Step 3**: Build and Deploy
```bash
# Build container
docker build -t deepenclient-api .

# Tag for ECR
aws ecr get-login-password --region us-east-1 | docker login --username AWS --password-stdin $AWS_ACCOUNT.dkr.ecr.us-east-1.amazonaws.com
docker tag deepenclient-api:latest $AWS_ACCOUNT.dkr.ecr.us-east-1.amazonaws.com/deepenclient-api:latest

# Push to ECR
docker push $AWS_ACCOUNT.dkr.ecr.us-east-1.amazonaws.com/deepenclient-api:latest

# Create Lambda function
aws lambda create-function \
  --function-name deepenclient-api \
  --package-type Image \
  --code ImageUri=$AWS_ACCOUNT.dkr.ecr.us-east-1.amazonaws.com/deepenclient-api:latest \
  --role arn:aws:iam::$AWS_ACCOUNT:role/lambda-execution-role \
  --timeout 900 \
  --memory-size 2048 \
  --environment Variables="{BEDROCK_REGION=us-east-1,RDS_HOSTNAME=xxx}"
```

**Step 4**: Configure API Gateway
```bash
# Create HTTP API (cheaper, simpler than REST API)
aws apigatewayv2 create-api \
  --name deepenclient-api \
  --protocol-type HTTP \
  --target arn:aws:lambda:us-east-1:$AWS_ACCOUNT:function:deepenclient-api

# Enable CORS
aws apigatewayv2 update-api \
  --api-id $API_ID \
  --cors-configuration AllowOrigins="https://app.deepenclient.com",AllowMethods="*",AllowHeaders="*"
```

**Performance Optimization**:
```python
# config.py - Add connection pooling for RDS
import os
from sqlalchemy import create_engine
from sqlalchemy.pool import NullPool, QueuePool

# Lambda: Use NullPool (connections don't persist across invocations)
# ECS: Use QueuePool (connection reuse)
is_lambda = os.environ.get('AWS_LAMBDA_FUNCTION_NAME') is not None

engine = create_engine(
    database_url,
    poolclass=NullPool if is_lambda else QueuePool,
    pool_size=5 if not is_lambda else None,
    max_overflow=10 if not is_lambda else None
)
```

---

### 6. Web Research: DuckDuckGo → Keep + Enhancement

**Current Implementation**: DuckDuckGo API (free, no auth)
**Recommendation**: **Keep DuckDuckGo** + optional AWS Kendra for internal documents

**Why Keep DuckDuckGo**:
- ✅ Free and reliable
- ✅ No rate limits with current implementation
- ✅ Works well for public web research
- ✅ No migration effort needed

**Optional Enhancement** (Phase 4):
```python
# Add AWS Kendra for internal company documents
import boto3

kendra_client = boto3.client('kendra', region_name='us-east-1')

def search_internal_docs(query: str, company_name: str):
    """Search company-specific documents in Kendra"""
    response = kendra_client.query(
        IndexId='your-kendra-index-id',
        QueryText=query,
        AttributeFilter={
            'EqualsTo': {
                'Key': 'company',
                'Value': {'StringValue': company_name}
            }
        }
    )
    return response['ResultItems']

# Hybrid search: DuckDuckGo (public) + Kendra (internal)
async def comprehensive_research(company_name: str):
    public_results = await duckduckgo_search(company_name)
    internal_results = search_internal_docs(company_name, company_name)

    return {
        'public_intelligence': public_results,
        'internal_knowledge': internal_results
    }
```

---

## Infrastructure as Code (IaC)

**Recommended**: AWS CDK (Python)

**Why CDK over Terraform/CloudFormation**:
- ✅ Python-native (matches your tech stack)
- ✅ Type-safe with IDE autocomplete
- ✅ Reusable constructs and patterns
- ✅ Built-in best practices

**Project Structure**:
```
infrastructure/
├── app.py                 # CDK app entry point
├── requirements.txt       # CDK dependencies
├── stacks/
│   ├── network_stack.py   # VPC, subnets, security groups
│   ├── database_stack.py  # RDS PostgreSQL
│   ├── compute_stack.py   # Lambda or ECS Fargate
│   ├── storage_stack.py   # S3, CloudFront
│   └── auth_stack.py      # Cognito user pools
└── cdk.json
```

**Example Stack** (Lambda + API Gateway):
```python
# infrastructure/stacks/compute_stack.py
from aws_cdk import (
    Stack,
    aws_lambda as lambda_,
    aws_apigatewayv2 as apigw,
    aws_apigatewayv2_integrations as integrations,
    Duration
)
from constructs import Construct

class ComputeStack(Stack):
    def __init__(self, scope: Construct, id: str, **kwargs):
        super().__init__(scope, id, **kwargs)

        # Lambda function from container
        api_function = lambda_.DockerImageFunction(
            self, "DeepenClientAPI",
            code=lambda_.DockerImageCode.from_image_asset("../"),
            timeout=Duration.minutes(15),
            memory_size=2048,
            environment={
                "BEDROCK_REGION": "us-east-1",
                "RDS_SECRET_ARN": self.node.try_get_context("rds_secret_arn")
            }
        )

        # Grant Bedrock permissions
        api_function.add_to_role_policy(
            iam.PolicyStatement(
                actions=[
                    "bedrock:InvokeModel",
                    "bedrock:InvokeModelWithResponseStream"
                ],
                resources=["*"]
            )
        )

        # HTTP API Gateway
        http_api = apigw.HttpApi(
            self, "DeepenClientHttpAPI",
            cors_preflight=apigw.CorsPreflightOptions(
                allow_origins=["https://app.deepenclient.com"],
                allow_methods=[apigw.CorsHttpMethod.ANY],
                allow_headers=["*"]
            )
        )

        # Lambda integration
        http_api.add_routes(
            path="/{proxy+}",
            methods=[apigw.HttpMethod.ANY],
            integration=integrations.HttpLambdaIntegration(
                "LambdaIntegration",
                api_function
            )
        )

        # Output API URL
        CfnOutput(self, "ApiUrl", value=http_api.url)
```

**Deploy**:
```bash
cd infrastructure
pip install -r requirements.txt
cdk deploy --all
```

---

## Step-by-Step Migration Roadmap

### Phase 1: Foundation (Week 1-2)

**Objectives**: Set up AWS account, IAM, and core services

**Tasks**:
- [x] Create AWS account and enable billing alerts
- [x] Set up AWS Organizations and IAM Identity Center (if multi-user)
- [x] Create deployment IAM role with necessary permissions
- [x] Set up CDK project structure
- [x] Configure AWS Secrets Manager for credentials
- [x] Deploy VPC with public/private subnets (if using RDS)

**Validation**:
```bash
# Test IAM permissions
aws sts get-caller-identity

# Test Bedrock access
aws bedrock list-foundation-models --region us-east-1
```

---

### Phase 2: Database Migration (Week 2-3)

**Objectives**: Migrate SQLite → RDS PostgreSQL

**Tasks**:
- [x] Deploy RDS PostgreSQL instance (db.t4g.micro)
- [x] Enable pgvector extension
- [x] Run schema migration scripts
- [x] Export data from SQLite
- [x] Import data to PostgreSQL
- [x] Update database connection code
- [x] Test all CRUD operations

**Migration Script**:
```python
# scripts/migrate_db.py
from database.models import init_database
import sqlite3
import psycopg2

def run_migration():
    # 1. Create PostgreSQL schema
    init_database()  # Updated to use PostgreSQL

    # 2. Export from SQLite
    sqlite_data = export_sqlite_data('database/deepenclient.db')

    # 3. Import to PostgreSQL
    import_to_postgres(sqlite_data, os.environ['RDS_CONNECTION_STRING'])

    # 4. Verify data integrity
    assert verify_migration() == True

    print("✅ Database migration complete!")

if __name__ == "__main__":
    run_migration()
```

**Rollback Plan**: Keep SQLite database as backup until Phase 4 validation complete

---

### Phase 3: LLM Migration (Week 3-4)

**Objectives**: Replace OpenAI → Amazon Bedrock

**Tasks**:
- [x] Install `langchain-aws` package
- [x] Update LLM initialization code
- [x] Configure AWS credentials via IAM roles
- [x] Update JSON parsing logic for Bedrock responses
- [x] Test all agent workflows (Phase 1 research, Phase 2 meeting analysis)
- [x] Set up Bedrock Guardrails for content safety
- [x] Benchmark performance and cost

**Code Changes**:
```python
# utils/llm_utils.py - BEFORE
from langchain_openai import ChatOpenAI

def get_text_llm():
    return ChatOpenAI(model="gpt-5", temperature=0)

# utils/llm_utils.py - AFTER
from langchain_aws import ChatBedrockConverse

def get_text_llm():
    return ChatBedrockConverse(
        model="anthropic.claude-3-5-sonnet-20241022-v2:0",
        temperature=0,
        region_name=os.environ.get('BEDROCK_REGION', 'us-east-1')
    )
```

**Testing**:
```bash
# Test Phase 1 prospect research
python agents/prospect_research.py

# Test Phase 2 meeting intelligence
python agents/meeting_intelligence.py

# Compare outputs with OpenAI version (quality check)
```

**Monitoring**:
```python
# Add CloudWatch metrics
import boto3
cloudwatch = boto3.client('cloudwatch')

def log_bedrock_invocation(model_id: str, tokens: int, latency_ms: int):
    cloudwatch.put_metric_data(
        Namespace='DeepenClient/Bedrock',
        MetricData=[
            {
                'MetricName': 'TokensUsed',
                'Value': tokens,
                'Unit': 'Count',
                'Dimensions': [{'Name': 'Model', 'Value': model_id}]
            },
            {
                'MetricName': 'Latency',
                'Value': latency_ms,
                'Unit': 'Milliseconds'
            }
        ]
    )
```

---

### Phase 4: Authentication Migration (Week 4-5)

**Objectives**: Replace JWT → AWS Cognito

**Tasks**:
- [x] Create Cognito User Pool and App Client
- [x] Configure Managed Login UI (no custom UI needed)
- [x] Migrate existing users to Cognito
- [x] Update FastAPI backend for Cognito JWT verification
- [x] Update React frontend with AWS Amplify
- [x] Test login/logout/registration flows
- [x] Enable MFA (optional but recommended)

**Frontend Changes**:
```typescript
// web/src/lib/auth.ts - NEW FILE
import { Amplify } from 'aws-amplify';
import { signIn, signOut, signUp, getCurrentUser, fetchAuthSession } from 'aws-amplify/auth';

Amplify.configure({
  Auth: {
    Cognito: {
      userPoolId: import.meta.env.VITE_COGNITO_USER_POOL_ID,
      userPoolClientId: import.meta.env.VITE_COGNITO_CLIENT_ID,
      region: import.meta.env.VITE_AWS_REGION
    }
  }
});

export const auth = {
  signIn,
  signOut,
  signUp,
  getCurrentUser,
  getToken: async () => {
    const session = await fetchAuthSession();
    return session.tokens?.idToken?.toString();
  }
};
```

**Backend Changes**:
```python
# api_server.py - Update authentication middleware
from fastapi import Depends, HTTPException
from fastapi.security import HTTPBearer
import jwt
from jwt import PyJWKClient

security = HTTPBearer()
jwks_client = PyJWKClient(os.environ['COGNITO_JWKS_URL'])

async def get_current_user(credentials = Depends(security)):
    try:
        token = credentials.credentials
        signing_key = jwks_client.get_signing_key_from_jwt(token)
        user_data = jwt.decode(
            token,
            signing_key.key,
            algorithms=["RS256"],
            audience=os.environ['COGNITO_CLIENT_ID']
        )
        return user_data
    except Exception as e:
        raise HTTPException(status_code=401, detail="Invalid token")
```

---

### Phase 5: API Deployment (Week 5-6)

**Objectives**: Deploy FastAPI to AWS Lambda or ECS Fargate

**Option A: Lambda Deployment**

**Tasks**:
- [x] Create Dockerfile with Mangum adapter
- [x] Build and push to Amazon ECR
- [x] Create Lambda function from container image
- [x] Configure API Gateway HTTP API
- [x] Set up environment variables and secrets
- [x] Configure CloudWatch Logs
- [x] Test all API endpoints

```bash
# Deploy script
./scripts/deploy_lambda.sh

# Test deployment
curl https://<api-id>.execute-api.us-east-1.amazonaws.com/api/clients \
  -H "Authorization: Bearer $COGNITO_TOKEN"
```

**Option B: ECS Fargate Deployment**

**Tasks**:
- [x] Create ECS cluster
- [x] Create task definition (1 vCPU, 2 GB RAM)
- [x] Create Application Load Balancer
- [x] Configure auto-scaling (2-10 tasks)
- [x] Set up health checks
- [x] Configure CloudWatch Container Insights

```bash
# Deploy with CDK
cd infrastructure
cdk deploy ComputeStack
```

---

### Phase 6: Frontend Deployment (Week 6)

**Objectives**: Deploy React app to S3 + CloudFront

**Tasks**:
- [x] Create S3 bucket for static hosting
- [x] Configure CloudFront distribution
- [x] Request SSL certificate via ACM
- [x] Set up custom domain (app.deepenclient.com)
- [x] Configure GitHub Actions for CI/CD
- [x] Test frontend with AWS backend

**Deployment**:
```bash
# One-time setup
aws s3 mb s3://deepenclient-web-prod
aws cloudfront create-distribution --config file://cloudfront-config.json

# Automated deployment (via GitHub Actions)
git push origin main  # Triggers deployment
```

**CloudFront Configuration**:
```json
{
  "Origins": [{
    "DomainName": "deepenclient-web-prod.s3.amazonaws.com",
    "Id": "S3Origin"
  }],
  "DefaultCacheBehavior": {
    "TargetOriginId": "S3Origin",
    "ViewerProtocolPolicy": "redirect-to-https",
    "CachePolicyId": "658327ea-f89d-4fab-a63d-7e88639e58f6"  # CachingOptimized
  },
  "CustomErrorResponses": [{
    "ErrorCode": 404,
    "ResponseCode": 200,
    "ResponsePagePath": "/index.html"  # SPA routing
  }]
}
```

---

### Phase 7: Observability & Monitoring (Week 7)

**Objectives**: Set up comprehensive monitoring and alerting

**Tasks**:
- [x] Enable CloudWatch Logs for Lambda/ECS
- [x] Set up CloudWatch Dashboards
- [x] Configure X-Ray tracing
- [x] Create CloudWatch Alarms
- [x] Set up SNS for alerts
- [x] Enable CloudWatch RUM for frontend

**Monitoring Stack**:
```python
# infrastructure/stacks/monitoring_stack.py
from aws_cdk import (
    aws_cloudwatch as cloudwatch,
    aws_cloudwatch_actions as cw_actions,
    aws_sns as sns
)

class MonitoringStack(Stack):
    def __init__(self, scope, id, api_function, **kwargs):
        super().__init__(scope, id, **kwargs)

        # SNS topic for alerts
        alert_topic = sns.Topic(self, "AlertTopic")
        alert_topic.add_subscription(
            sns_subs.EmailSubscription("devops@deepenclient.com")
        )

        # Lambda error alarm
        error_alarm = cloudwatch.Alarm(
            self, "APIErrorAlarm",
            metric=api_function.metric_errors(),
            threshold=10,
            evaluation_periods=1,
            alarm_description="API Lambda errors exceeded threshold"
        )
        error_alarm.add_alarm_action(cw_actions.SnsAction(alert_topic))

        # Dashboard
        dashboard = cloudwatch.Dashboard(self, "DeepenClientDashboard")
        dashboard.add_widgets(
            cloudwatch.GraphWidget(
                title="API Invocations",
                left=[api_function.metric_invocations()]
            ),
            cloudwatch.GraphWidget(
                title="API Errors",
                left=[api_function.metric_errors()]
            ),
            cloudwatch.GraphWidget(
                title="API Duration",
                left=[api_function.metric_duration()]
            )
        )
```

**Key Metrics to Monitor**:
- Lambda invocations, errors, duration, throttles
- Bedrock token usage, latency, errors
- RDS connections, CPU, storage
- API Gateway 4xx/5xx errors, latency
- CloudFront cache hit rate, data transfer

---

### Phase 8: Cost Optimization & Validation (Week 8)

**Objectives**: Optimize costs and validate production readiness

**Tasks**:
- [x] Review CloudWatch cost and usage
- [x] Enable AWS Cost Explorer and Budgets
- [x] Purchase Savings Plans (Lambda/Fargate)
- [x] Optimize Bedrock usage with prompt caching
- [x] Load testing with realistic traffic
- [x] Security audit (AWS Inspector, GuardDuty)
- [x] Disaster recovery testing
- [x] Documentation update

**Cost Optimization Strategies**:

1. **Bedrock Prompt Caching** (30% savings):
```python
from langchain_aws import ChatBedrockConverse

llm = ChatBedrockConverse(
    model="anthropic.claude-3-5-sonnet-20241022-v2:0",
    temperature=0,
    # Enable prompt caching for repeated system prompts
    additional_model_request_fields={
        "promptCaching": {"enabled": True}
    }
)
```

2. **Intelligent Prompt Routing** (30% cost reduction):
```python
# Route simple queries to Haiku, complex to Sonnet
from langchain_aws import ChatBedrockConverse

def get_llm_by_complexity(query: str):
    complexity_score = estimate_complexity(query)

    if complexity_score < 0.3:
        # Simple query → Claude Haiku
        return ChatBedrockConverse(
            model="anthropic.claude-3-5-haiku-20250514-v1:0"
        )
    else:
        # Complex query → Claude Sonnet
        return ChatBedrockConverse(
            model="anthropic.claude-3-5-sonnet-20241022-v2:0"
        )
```

3. **Lambda Savings Plan** (50% savings):
```bash
# Purchase Compute Savings Plan
aws savingsplans create-savings-plan \
  --savings-plan-offering-id <offering-id> \
  --commitment 50  # $50/hour commitment
  --upfront-payment-amount 0
```

4. **RDS Reserved Instance** (40% savings):
```bash
# Purchase RDS Reserved Instance (1-year)
aws rds purchase-reserved-db-instances-offering \
  --reserved-db-instances-offering-id <offering-id> \
  --db-instance-count 1
```

**Load Testing**:
```python
# scripts/load_test.py
import asyncio
import aiohttp
from locust import HttpUser, task, between

class DeepenClientUser(HttpUser):
    wait_time = between(1, 5)

    @task(3)
    def get_clients(self):
        self.client.get("/api/clients", headers={"Authorization": f"Bearer {self.token}"})

    @task(1)
    def create_meeting_log(self):
        self.client.post("/api/meeting-logs", json={"content": "Test log"})

# Run: locust -f scripts/load_test.py --host https://api.deepenclient.com
```

**Success Criteria**:
- ✅ All API endpoints respond < 2s (p95)
- ✅ Frontend loads < 3s (CloudFront cache hit)
- ✅ Zero critical security vulnerabilities
- ✅ Monthly cost < $1000 for 10K users
- ✅ 99.9% uptime (measured over 30 days)

---

## Security Best Practices

### 1. IAM Least Privilege
```python
# CDK - Minimal Lambda permissions
api_function.add_to_role_policy(
    iam.PolicyStatement(
        actions=[
            "bedrock:InvokeModel",  # Only what's needed
            "secretsmanager:GetSecretValue"
        ],
        resources=[
            f"arn:aws:bedrock:{region}::foundation-model/anthropic.claude*",
            f"arn:aws:secretsmanager:{region}:{account}:secret:deepenclient/*"
        ]
    )
)
```

### 2. Secrets Management
```python
# Never hardcode credentials - use Secrets Manager
import boto3
import json

secrets_client = boto3.client('secretsmanager')

def get_db_credentials():
    secret_value = secrets_client.get_secret_value(SecretId='deepenclient/rds')
    return json.loads(secret_value['SecretString'])

# Use in database connection
db_creds = get_db_credentials()
db_url = f"postgresql://{db_creds['username']}:{db_creds['password']}@{db_creds['host']}/deepenclient"
```

### 3. Encryption
```yaml
At Rest:
  - RDS: Enable encryption with KMS
  - S3: Server-side encryption (SSE-S3 or SSE-KMS)
  - Secrets Manager: Encrypted by default with KMS

In Transit:
  - API Gateway: HTTPS only (TLS 1.2+)
  - CloudFront: HTTPS only
  - RDS: Force SSL connections
```

### 4. Network Security
```python
# CDK - VPC configuration for RDS
vpc = ec2.Vpc(self, "DeepenClientVPC",
    max_azs=2,
    nat_gateways=0,  # Use VPC endpoints instead
    subnet_configuration=[
        ec2.SubnetConfiguration(
            name="Public",
            subnet_type=ec2.SubnetType.PUBLIC
        ),
        ec2.SubnetConfiguration(
            name="Isolated",
            subnet_type=ec2.SubnetType.PRIVATE_ISOLATED  # No internet access
        )
    ]
)

# RDS in isolated subnet
db_instance = rds.DatabaseInstance(
    self, "Database",
    vpc=vpc,
    vpc_subnets=ec2.SubnetSelection(subnet_type=ec2.SubnetType.PRIVATE_ISOLATED)
)
```

### 5. Bedrock Guardrails
```python
# Configure content filtering
import boto3

bedrock_client = boto3.client('bedrock', region_name='us-east-1')

# Create guardrail
guardrail_response = bedrock_client.create_guardrail(
    name='deepenclient-content-filter',
    description='Block harmful content and PII',
    contentPolicyConfig={
        'filtersConfig': [
            {'type': 'SEXUAL', 'inputStrength': 'HIGH', 'outputStrength': 'HIGH'},
            {'type': 'VIOLENCE', 'inputStrength': 'HIGH', 'outputStrength': 'HIGH'},
            {'type': 'HATE', 'inputStrength': 'HIGH', 'outputStrength': 'HIGH'},
            {'type': 'INSULTS', 'inputStrength': 'MEDIUM', 'outputStrength': 'MEDIUM'},
            {'type': 'MISCONDUCT', 'inputStrength': 'MEDIUM', 'outputStrength': 'MEDIUM'},
            {'type': 'PROMPT_ATTACK', 'inputStrength': 'HIGH', 'outputStrength': 'NONE'}
        ]
    },
    sensitiveInformationPolicyConfig={
        'piiEntitiesConfig': [
            {'type': 'EMAIL', 'action': 'ANONYMIZE'},
            {'type': 'PHONE', 'action': 'ANONYMIZE'},
            {'type': 'SSN', 'action': 'BLOCK'}
        ]
    }
)

# Use guardrail with Bedrock
llm = ChatBedrockConverse(
    model="anthropic.claude-3-5-sonnet-20241022-v2:0",
    guardrail_identifier=guardrail_response['guardrailId'],
    guardrail_version='1'
)
```

---

## Disaster Recovery & Backup

### RDS Automated Backups
```python
# CDK - RDS with backup configuration
db_instance = rds.DatabaseInstance(
    self, "Database",
    backup_retention=Duration.days(7),  # 7-day retention
    preferred_backup_window="03:00-04:00",  # Daily at 3 AM UTC
    deletion_protection=True,  # Prevent accidental deletion
    copy_tags_to_snapshot=True
)
```

### Multi-Region Disaster Recovery (Optional)
```python
# Deploy to secondary region for DR
class DisasterRecoveryStack(Stack):
    def __init__(self, scope, id, **kwargs):
        super().__init__(scope, id, env=Environment(region='us-west-2'), **kwargs)

        # Replicate S3 bucket
        primary_bucket = s3.Bucket.from_bucket_name(
            self, "PrimaryBucket",
            "deepenclient-web-prod"
        )

        dr_bucket = s3.Bucket(
            self, "DRBucket",
            bucket_name="deepenclient-web-dr",
            versioned=True
        )

        # Set up S3 replication
        cfn_bucket = primary_bucket.node.default_child
        cfn_bucket.add_property_override(
            'ReplicationConfiguration',
            {
                'Role': replication_role.role_arn,
                'Rules': [{
                    'Status': 'Enabled',
                    'Destination': {'Bucket': dr_bucket.bucket_arn}
                }]
            }
        )
```

---

## Migration Checklist

### Pre-Migration
- [ ] AWS account created and configured
- [ ] IAM roles and policies set up
- [ ] Development environment tested
- [ ] CDK/IaC project initialized
- [ ] Backup of current SQLite database
- [ ] Test data prepared

### Migration Execution
- [ ] Phase 1: Foundation complete
- [ ] Phase 2: Database migrated and validated
- [ ] Phase 3: LLM switched to Bedrock
- [ ] Phase 4: Cognito authentication working
- [ ] Phase 5: API deployed to AWS
- [ ] Phase 6: Frontend deployed to CloudFront
- [ ] Phase 7: Monitoring and alerting configured
- [ ] Phase 8: Cost optimization applied

### Post-Migration
- [ ] Load testing completed
- [ ] Security audit passed
- [ ] Documentation updated
- [ ] Team training completed
- [ ] Old infrastructure decommissioned
- [ ] Cost monitoring in place

---

## Cost Estimation Summary

### Serverless Architecture (Recommended)
**Monthly cost for 10K users, 50K API requests**:

| Service | Configuration | Monthly Cost |
|---------|--------------|--------------|
| Lambda | 50K invocations, 512MB, 10s avg | $80 |
| API Gateway | 50K requests | $50 |
| Bedrock | Claude Sonnet, 5M input + 2M output tokens | $400 |
| RDS PostgreSQL | db.t4g.micro, 20 GB storage | $120 |
| S3 + CloudFront | 10 GB storage, 100 GB transfer | $40 |
| Cognito | 10K MAUs | $50 |
| CloudWatch | Logs + metrics | $30 |
| Secrets Manager | 5 secrets | $10 |
| **Total** | | **~$780/month** |

**With Savings Plans** (50% Lambda, 30% Bedrock):
- Lambda: $40 (saved $40)
- Bedrock: $280 (saved $120)
- **Optimized Total**: **~$620/month**

### Container Architecture (ECS Fargate)
**Monthly cost for always-on 2 tasks**:

| Service | Configuration | Monthly Cost |
|---------|--------------|--------------|
| Fargate | 2 tasks, 1 vCPU/2GB, 24/7 | $180 |
| ALB | 50K LCU-hours | $30 |
| Bedrock | Same as above | $400 ($280 with savings) |
| RDS PostgreSQL | Same as above | $120 |
| S3 + CloudFront | Same as above | $40 |
| Cognito | Same as above | $50 |
| CloudWatch | Logs + metrics + Container Insights | $50 |
| **Total** | | **~$870/month** |

**With Savings Plans**:
- **Optimized Total**: **~$660/month**

---

## Next Steps

1. **Review this plan** with your team and stakeholders
2. **Choose architecture**: Serverless (Lambda) vs Container (Fargate)
3. **Set up AWS account** and enable billing alerts
4. **Start Phase 1** (Foundation) immediately
5. **Create CDK project** for infrastructure as code
6. **Schedule weekly checkpoints** to track progress

**Estimated Total Migration Time**: 6-8 weeks (with 1 developer)

**Questions to Consider**:
- What is your expected traffic volume and growth?
- Do you need multi-region deployment for compliance?
- What is your budget for AWS services?
- Do you need real-time processing or batch is acceptable?
- What are your latency requirements (global users)?

---

## Additional Resources

**AWS Official Documentation**:
- [Amazon Bedrock User Guide](https://docs.aws.amazon.com/bedrock/)
- [LangChain AWS Integration](https://python.langchain.com/docs/integrations/providers/aws/)
- [FastAPI on Lambda](https://aws.amazon.com/blogs/machine-learning/deploy-a-serverless-ml-inference-endpoint-of-large-language-models-using-fastapi-aws-lambda-and-aws-cdk/)
- [AWS CDK Python Workshop](https://cdkworkshop.com/30-python.html)
- [RDS PostgreSQL with pgvector](https://aws.amazon.com/blogs/database/build-generative-ai-applications-with-amazon-aurora-and-knowledge-bases-for-amazon-bedrock/)

**Community Resources**:
- [AWS Samples GitHub](https://github.com/aws-samples)
- [Bedrock Workshops](https://github.com/aws-samples/amazon-bedrock-workshop)
- [Serverless FastAPI Examples](https://github.com/aws-samples/serverless-fastapi)

---

**Document Version**: 1.0
**Last Updated**: 2025-10-10
**Author**: Claude (Anthropic)
**Contact**: For questions about this migration plan, consult with AWS Solutions Architects or Anthropic support for Bedrock-specific guidance.
