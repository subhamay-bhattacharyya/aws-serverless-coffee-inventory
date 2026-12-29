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

A serverless inventory app for coffee products. A React frontend, hosted on AWS Amplify, calls a REST API served through an API Gateway HTTP API on a custom domain. Four Python Lambda functions (GET, POST, PUT, DELETE) read and write items in a DynamoDB table keyed by `coffeeId`. Shared code comes from a Lambda layer, and all infrastructure is defined as CloudFormation nested stacks, so the same templates deploy to each environment.

---

## Architecture

``` mermaid
flowchart LR
    User["👤 User"] -->|HTTPS| Frontend
    User -->|HTTPS| Domain

    subgraph AWS["AWS Cloud"]
        Frontend["🖥️ Amplify frontend<br/>React app"]
        Domain["🔒 API custom domain"]
        ACM["📜 ACM certificate<br/>DNS validated"]
        Route53["🌍 Route 53 records"]
        API["🌐 API Gateway HTTP API<br/>stage: v1"]
        Get["⚙️ GET Lambda"]
        Post["⚙️ POST Lambda"]
        Put["⚙️ PUT Lambda"]
        Delete["⚙️ DELETE Lambda"]
        Layer["📚 Boto3 common layer"]
        SSM["🔑 SSM Parameter Store<br/>/shared/boto3_common_library"]
        DynamoDB["💾 DynamoDB<br/>coffee inventory table"]
        Logs["📝 CloudWatch Logs"]

        Frontend -->|API calls| Domain
        Domain -->|maps to stage| API
        ACM -.->|certificate| Domain
        Route53 -.->|alias record| Domain

        API -->|"GET /inventory"| Get
        API -->|"POST /inventory"| Post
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

    style User fill:#e1f5ff
    style Frontend fill:#fff3e0
    style Domain fill:#fff3e0
    style ACM fill:#fce4ec
    style Route53 fill:#fce4ec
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

1. The frontend, or any client, calls a route on the custom domain.
2. The custom domain forwards the request to the HTTP API stage (`v1`).
3. API Gateway invokes the matching Lambda function.
4. The function reads the table name from its `CUSTOM` environment variable and calls DynamoDB.
5. The function returns an API Gateway proxy response, and logs go to CloudWatch.

---

## API

The API is reachable at two addresses:

| Address | Example | Notes |
| --- | --- | --- |
| Custom domain | `https://coffee-inventory-api.devl.aws-projects.space/inventory?coffeeId=CF-000001` | The domain maps to the `v1` stage, so routes have no stage prefix |
| Default endpoint | `https://<api-id>.execute-api.us-east-1.amazonaws.com/v1/inventory?coffeeId=CF-000001` | The stage prefix is required here. Get the URL from the `ApiInvokeUrl` stack output |

The custom domain name is built from `CustomDomainSubDomainName`, the `Environment` and `CustomDomainBaseDomainName` in `cloudformation/parameters.json`. The values above are for the `devl` environment.

| Method | Route | Purpose | Success | Errors |
| --- | --- | --- | --- | --- |
| `GET` | `/inventory?coffeeId=<id>` | Returns the item's attributes (see `ATTRIBUTES_TO_FETCH` below) | `200` | `400` missing `coffeeId`, `404` not found |
| `POST` | `/inventory` | Creates an item from a JSON object body that includes `coffeeId` | `201` | `400` invalid body, `409` already exists |
| `PUT` | `/inventory/{coffeeId}` | Updates the attributes in a JSON object body | `200` | `400` invalid or empty body, `404` not found |
| `DELETE` | `/inventory/{coffeeId}` | Deletes the item | `200` | `404` not found |

All responses are JSON. DynamoDB numbers are returned as JSON numbers. The API allows requests from any origin (`Access-Control-Allow-Origin: *`).

### Example

```bash
curl "https://coffee-inventory-api.devl.aws-projects.space/inventory?coffeeId=CF-000001"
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

## Frontend

The React app in `front-end/` is built with Create React App (`react-scripts`). It is hosted on Amplify, and a manual GitHub Actions workflow (`.github/workflows/deploy-frontend-app.yaml`) builds and uploads it.

- **API base URL:** `front-end/src/config.js` exports `API_URL`, the custom-domain base URL. Routes are appended to it, for example `${API_URL}/inventory`.
- **API calls:** the app doesn't call the API yet.

Run it locally:

```bash
cd front-end
npm ci
npm start
```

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
| **ACM Certificate** | DNS-validated certificate for the API custom domain, from `cfn-aws-nested-acm-dns` | 🏗️ Configured, not yet deployed |
| **HTTP API Custom Domain** | Custom domain mapped to the `v1` stage, with a Route 53 alias record | 🏗️ Configured, not yet deployed |
| **Amplify Frontend** | Amplify app and branch that host the React app | 🏗️ Configured, not yet deployed |

---

## Key Features

### Infrastructure as Code

- Nested CloudFormation stacks for the table, roles, log groups, functions, API, integrations, custom domain, certificate and frontend hosting
- Parameter-driven multi-environment configuration (`devl`, `test`, `prod`)
- Deterministic resource naming (ProjectName-LambdaBaseName-Function-Environment-Region)

### Security

- DynamoDB encryption with an optional customer-managed KMS key
- Point-in-time recovery on the table
- Per-function IAM roles, so each function gets only the access it needs
- Layer ARN is resolved from SSM, so no ARNs are hard-coded
- TLS certificate for the API custom domain, validated with DNS

### CI/CD & Automation

- GitHub Actions validation and deployment
- Manual frontend deployment workflow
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
│   │   ├── deploy-frontend-app.yaml # Frontend build and Amplify deployment
│   │   ├── deploy-lambda.yaml       # Lambda deployment
│   │   ├── dynamodb-load.yaml       # Seed data load
│   │   ├── notify.yaml              # Notifications
│   │   └── setup-environments.yaml  # AWS environment setup
│   ├── ISSUE_TEMPLATE/              # Bug report and feature request templates
│   ├── CODEOWNERS                   # Repository ownership
│   ├── dependabot.yaml              # Dependency updates
│   └── PULL_REQUEST_TEMPLATE.md     # PR template
├── cloudformation/
│   ├── template.yaml                # Root stack: table, functions, API, domain, certificate, frontend
│   ├── parameters.json              # Stack parameters
│   └── stack-config.json            # Stack configuration
├── front-end/
│   ├── src/
│   │   ├── config.js                # API base URL
│   │   ├── App.jsx                  # Main component
│   │   └── main.jsx                 # Entry point
│   └── package.json                 # Frontend dependencies and scripts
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

Nested stack templates are hosted in separate repositories under [subhamay-bhattacharyya-cfn](https://github.com/subhamay-bhattacharyya-cfn), and the root stack references them by S3 URL:

| Nested template (S3 key) | Purpose |
| --- | --- |
| `cfn-nested-aws-dynamodb-table/template.yaml` | DynamoDB table |
| `cfn-nested-aws-cloudwatch-log-group/template.yaml` | Log groups (one per function) |
| `cfn-nested-aws-iam-roles-policies/template.yaml` | Function execution roles |
| `cfn-nested-aws-lambda-function/template.yaml` | Lambda functions |
| `cfn-nested-aws-api-gateway-http-api/template.yaml` | HTTP API |
| `cfn-nested-aws-api-gateway-http-api-integration/template.yaml` | Route integrations and invoke permissions |
| `cfn-nested-aws-api-gateway-http-api-stage/template.yaml` | HTTP API stage |
| `cfn-nested-aws-api-gateway-http-api-custom-domain/template.yaml` | Custom domain, API mapping and Route 53 alias record |
| `cfn-aws-nested-acm-dns/template.yaml` | ACM certificate with DNS validation |
| `cfn-nested-aws-amplify-frontend-deploy/template.yaml` | Amplify app and branch |

---

## Deployment

1. **Upload the nested templates** to the bucket given by `NestedStacksS3BucketName`, under the S3 keys in the table above.
2. **Publish the boto3 common layer** and store its ARN in SSM at `/shared/boto3_common_library`. CloudFormation resolves this value at deploy time, so the deploying identity needs `ssm:GetParameters` on it.
3. **Check the Route 53 hosted zone.** `CustomDomainHostedZoneId` must be a public hosted zone in the deploying account that serves `CustomDomainBaseDomainName`. The certificate's DNS validation and the API alias record are written to this zone. If the zone is in another account, or the domain isn't delegated to it, the stack fails with a Route 53 `403` or the certificate doesn't validate.
4. **Deploy the root stack**:

```bash
aws cloudformation deploy \
  --template-file cloudformation/template.yaml \
  --stack-name aws-serverless-coffee-inventory-stack \
  --parameter-overrides file://cloudformation/parameters.json \
  --capabilities CAPABILITY_NAMED_IAM \
  --region us-east-1
```

- **Check the outputs.** `ApiCustomDomainUrl`, `ApiInvokeUrl`, `InventoryGetItemUrl` and `AmplifyBranchUrl` should all be present.
- **Deploy the frontend** with the `deploy-frontend-app.yaml` workflow, or upload a build manually.
- **Load the seed data:**

```bash
cd seed-data
pip install -r requirements.txt
python3 csv-to-dynamodb-json.py --help
```

### Stack parameters

`cloudformation/parameters.json` sets the values for the environment. The custom-domain and Amplify parameters have defaults in the template, but `CustomDomainCertificateArn` no longer exists, since the certificate is now created by the `InventoryCertificate` stack.

| Parameter | Purpose | Current value |
| --- | --- | --- |
| `Environment` | Environment label, used in names and the domain | `devl` |
| `ProjectName` | Name prefix | `proj-ztc` |
| `CustomDomainBaseDomainName` | Base domain for the API and the frontend | `aws-projects.space` |
| `CustomDomainSubDomainName` | Subdomain label for the API | `coffee-inventory-api` |
| `CustomDomainHostedZoneId` | Route 53 zone that serves the base domain | `Z0019965XN60B1DQFBPF` |
| `StageName` | HTTP API stage, shared by the stage and the custom domain | `v1` |
| `AmplifyAppName` | Amplify app name | `coffee-inventory-frontend` |
| `AmplifyBranchName` | Amplify branch that deployments are published to | `main` |
| `AmplifySubDomainName` | Subdomain prefix for the frontend | `coffee-inventory` |

---

## Next Steps

1. Deploy the root stack and confirm the custom domain serves `/inventory` without a stage prefix
2. Connect the frontend to the API by calling `API_URL` from `front-end/src/config.js`
3. Decide the write-side rules for PUT and DELETE (for example, which attributes may be updated)
4. Add tests for the four handlers

---

## Contributing

See [CONTRIBUTING.md](CONTRIBUTING.md) for guidelines.

---

## Credits

This project is an implementation of Lucy Wang's **Zero to Cloud Intermediate AWS Cloud Projects: Complete Step-by-step Guide** project, **[Serverless Cloud Dictionary Application](https://learn.zerotocloud.co/courses/5-intermediate-aws-cloud-projects/lectures/60504303)**.

---

## License

MIT
