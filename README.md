# Serverless Inventory Management on AWS

<!-- Row 1: Status - Most Important -->
[![Release](https://img.shields.io/github/v/release/subhamay-bhattacharyya/aws-serverless-coffee-inventory?label=Release)](https://github.com/subhamay-bhattacharyya/aws-serverless-coffee-inventory/releases)&nbsp;[![Release Workflow](https://github.com/subhamay-bhattacharyya/aws-serverless-coffee-inventory/actions/workflows/ci.yaml/badge.svg)](https://github.com/subhamay-bhattacharyya/aws-serverless-coffee-inventory/actions/workflows/ci.yaml)&nbsp;[![Issues](https://img.shields.io/github/issues/subhamay-bhattacharyya/aws-serverless-coffee-inventory)](https://github.com/subhamay-bhattacharyya/aws-serverless-coffee-inventory/issues)&nbsp;[![Last Commit](https://img.shields.io/github/last-commit/subhamay-bhattacharyya/aws-serverless-coffee-inventory)](https://github.com/subhamay-bhattacharyya/aws-serverless-coffee-inventory/commits)

<!-- Row 2: Code Quality -->
[![Top Language](https://img.shields.io/badge/Languages-Python%20%7C%20YAML-blue)](https://github.com/subhamay-bhattacharyya/aws-serverless-coffee-inventory)&nbsp;[![Commits](https://img.shields.io/github/commit-activity/t/subhamay-bhattacharyya/aws-serverless-coffee-inventory)](https://github.com/subhamay-bhattacharyya/aws-serverless-coffee-inventory/commits)

<!-- Row 3: Tech Stack -->
[![CloudFormation](https://img.shields.io/badge/CloudFormation-IaC-orange?logo=amazonaws&logoColor=white)](https://aws.amazon.com/cloudformation/)&nbsp;[![Built with Claude Code](https://img.shields.io/badge/Built_with-Claude_Code-D97757?logo=anthropic&logoColor=white)](https://claude.ai/)

<!-- Row 4: Repository Info -->
[![Files](https://img.shields.io/github/directory-file-count/subhamay-bhattacharyya/aws-serverless-coffee-inventory)](https://github.com/subhamay-bhattacharyya/aws-serverless-coffee-inventory)&nbsp;[![Repo Size](https://img.shields.io/github/repo-size/subhamay-bhattacharyya/aws-serverless-coffee-inventory)](https://github.com/subhamay-bhattacharyya/aws-serverless-coffee-inventory)&nbsp;[![Release Date](https://img.shields.io/github/release-date/subhamay-bhattacharyya/aws-serverless-coffee-inventory)](https://github.com/subhamay-bhattacharyya/aws-serverless-coffee-inventory/releases)

<!-- Row 5: Custom Metrics -->
[![Custom Endpoint](https://img.shields.io/endpoint?url=https://gist.githubusercontent.com/bsubhamay/aa88f0255ade907617767d8af7a15e67/raw/aws-serverless-coffee-inventory.json)](https://gist.github.com/subhamay-bhattacharyya/aa88f0255ade907617767d8af7a15e67)

---

## Overview

A serverless REST API for managing a coffee product inventory on AWS. Items are stored in a DynamoDB table keyed by `coffeeId` and are served through an API Gateway HTTP API backed by four Python Lambda functions (GET, POST, PUT, DELETE). Shared code comes from a Lambda layer, and all infrastructure is defined as CloudFormation nested stacks so the same templates deploy to each environment.

---

## Architecture

``` mermaid
flowchart LR
    Client["👤 Client"] -->|HTTPS| API

    subgraph AWS["AWS Cloud"]
        API["🌐 API Gateway HTTP API<br/>stage: v1"]
        Get["⚙️ GET Lambda"]
        Post["⚙️ POST Lambda"]
        Put["⚙️ PUT Lambda"]
        Delete["⚙️ DELETE Lambda"]
        Layer["📚 Boto3 common layer"]
        SSM["🔑 SSM Parameter Store<br/>/shared/boto3_common_library"]
        DynamoDB["💾 DynamoDB<br/>coffee inventory table"]
        Logs["📝 CloudWatch Logs"]

        API -->|GET /inventory| Get
        API -->|POST /inventory| Post
        API -->|"PUT /inventory/{coffeeId}"| Put
        API -->|"DELETE /inventory/{coffeeId}"| Delete

        Get --> DynamoDB
        Post --> DynamoDB
        Put --> DynamoDB
        Delete --> DynamoDB

        SSM -.->|layer ARN at deploy time| Layer
        Layer -.->|attached to| Get
        Layer -.->|attached to| Post
        Layer -.->|attached to| Put
        Layer -.->|attached to| Delete

        Get --> Logs
        Post --> Logs
        Put --> Logs
        Delete --> Logs
    end

    style Client fill:#e1f5ff
    style API fill:#fff3e0
    style Get fill:#f3e5f5
    style Post fill:#f3e5f5
    style Put fill:#f3e5f5
    style Delete fill:#f3e5f5
    style Layer fill:#f3e5f5
    style SSM fill:#fce4ec
    style DynamoDB fill:#e8f5e9
    style Logs fill:#fff3e0
```

### Request flow

1. A client calls one of the four routes on the HTTP API.
2. API Gateway invokes the matching Lambda function.
3. The function reads the table name from its `CUSTOM` environment variable and calls DynamoDB.
4. The function returns an API Gateway proxy response, and logs go to CloudWatch.

---

## API

Base URL: the `InventoryHttpApiEndpoint` stack output, plus the `v1` stage.

| Method | Route | Purpose | Success | Errors |
| --- | --- | --- | --- | --- |
| `GET` | `/inventory?coffeeId=<id>` | Returns the item's attributes (see `ATTRIBUTES_TO_FETCH` below) | `200` | `400` missing `coffeeId`, `404` not found |
| `POST` | `/inventory` | Creates an item from a JSON object body that includes `coffeeId` | `201` | `400` invalid body, `409` already exists |
| `PUT` | `/inventory/{coffeeId}` | Updates the attributes in a JSON object body | `200` | `400` invalid or empty body, `404` not found |
| `DELETE` | `/inventory/{coffeeId}` | Deletes the item | `200` | `404` not found |

All responses are JSON. Numbers in DynamoDB are returned as JSON numbers.

### Example

```bash
curl "$BASE_URL/v1/inventory?coffeeId=CF-000001"
```

```json
{
  "coffeeId": "CF-000001",
  "category": "Espresso Beans",
  "productName": "Espresso Forte 1kg",
  "quantityOnHand": 153,
  "status": "In Stock",
  "unitPrice": 26.59
}
```

---

## Data Model

Each item describes one coffee product. `coffeeId` is the partition key.

| Attribute | Type | Example |
| --- | --- | --- |
| `coffeeId` | String (key) | `CF-000001` |
| `allergens` | List | `[]` |
| `category` | String | `Espresso Beans` |
| `lastRestocked` | String (date) | `2026-12-16` |
| `leadTimeDays` | Number | `1` |
| `origin` | String | `Blend` |
| `productName` | String | `Espresso Forte 1kg` |
| `quantityOnHand` | Number | `153` |
| `reorderLevel` | Number | `13` |
| `roast` | String | `Dark` |
| `size` | String | `1kg` |
| `sku` | String | `SKU-ESP-7912` |
| `status` | String | `In Stock` |
| `storeLocation` | String | `Downtown` |
| `supplier` | String | `Metro Bean Supply` |
| `unitCost` | Number | `13.35` |
| `unitPrice` | Number | `26.59` |

The seed loader in `seed-data/` checks for the required columns listed in `csv-to-dynamodb-json.py`.

---

## Lambda Functions

Each function lives in `lambda/<name>/index.py`. The entry point is `index.handler`, on Python 3.12.

| Folder | Function | Notes |
| --- | --- | --- |
| `lambda/inventory-get/` | GET | Returns only the attributes marked `True` in `ATTRIBUTES_TO_FETCH` |
| `lambda/inventory-post/` | POST | Conditional write, so an existing `coffeeId` is never overwritten |
| `lambda/inventory-put/` | PUT | Reads the item first, then updates the given attributes; `coffeeId` cannot be changed |
| `lambda/inventory-delete/` | DELETE | Reads the item first, then deletes it |

Configuration shared by the functions:

- **`CUSTOM` environment variable**: a JSON object with `DYNAMODB_TABLE_NAME`, set by the root stack.
- **`KEY_ATTRIBUTE`**: the partition key name (`coffeeId`), defined once in each file.
- **Shared layer**: `structured_logging` (AWS Lambda Powertools logging) and `common.dynamodb` / `common.core` come from the boto3 common layer. The layer's ARN is read from SSM Parameter Store at `/shared/boto3_common_library`.

### Changing which attributes GET returns

Edit `ATTRIBUTES_TO_FETCH` in `lambda/inventory-get/index.py`. Set an attribute to `False` to leave it out of the response, or delete it from the map. Attributes not in the map are never returned.

---

## Features & Status

| Component | Purpose | Status |
| --- | --- | --- |
| **DynamoDB Table** | Coffee inventory, keyed by `coffeeId`, with streams, encryption and PITR | ✅ Complete |
| **Seed Data Loader** | Loads `seed-data/coffee-inventory.csv` with BatchWriteItem | ✅ Complete |
| **CloudWatch Log Groups** | One per Lambda function, 14-day retention | ✅ Complete |
| **IAM Roles** | Per-function roles: read-only for GET, read-write for POST, PUT and DELETE | ✅ Complete |
| **Lambda Functions** | GET, POST, PUT and DELETE handlers | ✅ Complete |
| **HTTP API & Integrations** | `GET`, `POST`, `PUT` and `DELETE` routes on `/inventory` | ✅ Complete |
| **HTTP API Stage** | Auto-deploying `v1` stage | ✅ Complete |
| **HTTP API Custom Domain** | Custom domain for the API | 🏗️ Pending |

---

## Key Features

### Infrastructure as Code

- Nested CloudFormation stacks for the table, roles, log groups, functions, API and integrations
- Parameter-driven multi-environment configuration (`devl`, `test`, `prod`)
- Deterministic resource naming (ProjectName-LambdaBaseName-Function-Environment-Region)

### Security

- DynamoDB encryption with an optional customer-managed KMS key
- Point-in-time recovery on the table
- Per-function IAM roles, so each function gets only the access it needs
- Layer ARN is resolved from SSM, so no ARNs are hard-coded

### CI/CD & Automation

- GitHub Actions validation and deployment
- AWS OIDC keyless authentication
- Semantic versioning with conventional commits
- Automated CloudFormation template validation

---

## Project Structure

``` text
.
├── .claude/
│   └── .skills/                     # Project skills (contribution, CI workflow, package.json, README)
├── .devcontainer/
│   └── devcontainer.json            # Dev container setup
├── .env/
│   └── environments.yaml            # Environment configuration
├── .github/
│   ├── workflows/
│   │   ├── ci.yaml                  # Template validation and deployment
│   │   ├── claude.yaml              # Claude Code integration
│   │   ├── claude-code-review.yaml  # Claude Code review
│   │   ├── create-branch.yaml       # Issue-based branch automation
│   │   ├── delete.yaml              # CloudFormation stack deletion
│   │   ├── deploy.yaml              # CloudFormation stack deployment
│   │   ├── deploy-lambda.yaml       # Lambda deployment
│   │   ├── dynamodb-load.yaml       # Seed data load
│   │   ├── notify.yaml              # Notifications
│   │   └── setup-environments.yaml  # AWS environment setup
│   ├── ISSUE_TEMPLATE/              # Bug report and feature request templates
│   ├── CODEOWNERS                   # Repository ownership
│   ├── dependabot.yaml              # Dependency updates
│   └── PULL_REQUEST_TEMPLATE.md     # PR template
├── cloudformation/
│   ├── nested/
│   │   └── cfn-nested-aws-api-gateway-http-api-custom-domain/
│   │       └── template.yaml        # Nested template: API custom domain (pending)
│   ├── template.yaml                # Root stack: table, functions, API, integrations
│   ├── parameters.json              # Stack parameters
│   └── stack-config.json            # Stack configuration
├── lambda/
│   ├── inventory-delete/
│   │   └── index.py                 # DELETE /inventory/{coffeeId}
│   ├── inventory-get/
│   │   └── index.py                 # GET /inventory
│   ├── inventory-post/
│   │   └── index.py                 # POST /inventory
│   └── inventory-put/
│       └── index.py                 # PUT /inventory/{coffeeId}
├── seed-data/
│   ├── coffee-inventory.csv         # Sample inventory data
│   ├── csv-to-dynamodb-json.py      # CSV loader (BatchWriteItem)
│   └── requirements.txt             # Loader dependencies
├── .gitattributes                   # Git attribute settings
├── .gitignore                       # Git ignore rules
├── CLAUDE.md                        # Project guidelines
├── CONTRIBUTING.md                  # Contribution guidelines
├── CHANGELOG.md                     # Version history
├── PROGRESS.md                      # Implementation tracking
├── CODE_OF_CONDUCT.md               # Code of conduct
├── LICENSE                          # MIT License
└── README.md                        # This file
```

Nested stack templates for the table, log groups, IAM roles, Lambda functions and API integrations are hosted in a separate repository, [cfn-nested-aws-lambda-function](https://github.com/subhamay-bhattacharyya-cfn/cfn-nested-aws-lambda-function), and are referenced from the root stack by S3 URL.

---

## Deployment

1. Upload the nested stack templates to the bucket given by `NestedStacksS3BucketName`.
2. Make sure the boto3 common layer is published and its ARN is stored in SSM at `/shared/boto3_common_library`.
3. Deploy the root stack:

```bash
aws cloudformation deploy \
  --template-file cloudformation/template.yaml \
  --stack-name aws-serverless-coffee-inventory-stack \
  --parameter-overrides file://cloudformation/parameters.json \
  --capabilities CAPABILITY_NAMED_IAM \
  --region us-east-1
```

Then load the seed data:

```bash
cd seed-data
pip install -r requirements.txt
python3 csv-to-dynamodb-json.py --help
```

The deploying identity needs `ssm:GetParameters` on `/shared/boto3_common_library`, because CloudFormation resolves the layer ARN at deploy time.

---

## Next Steps

1. Add the HTTP API custom domain
2. Decide the write-side rules for PUT and DELETE (for example, which attributes may be updated)
3. Add tests for the four handlers

---

## Contributing

See [CONTRIBUTING.md](CONTRIBUTING.md) for guidelines.

---

## Credits

This project is an implementation of Lucy Wang's **Zero to Cloud: 5 AWS Cloud Projects to Become a Solutions Architect** project, **[Serverless Inventory Management on AWS (Performance Efficiency Pillar)](https://learn.zerotocloud.co/courses/5-aws-cloud-projects-to-become-a-solutions-architect/lectures/62850080)**.

---

## License

MIT
