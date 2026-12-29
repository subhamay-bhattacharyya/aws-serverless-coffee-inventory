# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Overview

This repository deploys the **Serverless Coffee Inventory** application: a React frontend on AWS Amplify, an API Gateway HTTP API on a custom domain, four Python Lambda functions (GET, POST, PUT, DELETE), and a DynamoDB table keyed by `coffeeId`. All infrastructure is defined in one root CloudFormation template that references nested stack templates by S3 URL.

**Key characteristics:**

- Root stack `cloudformation/template.yaml` with nested stacks loaded from `NestedStacksS3BucketName`
- Lambda code in `lambda/<name>/index.py`, using a shared boto3 layer for logging and DynamoDB helpers
- React app in `front-end/` (Create React App, `react-scripts`)
- HTTP API stage `v1`, mapped to a custom domain with an ACM certificate and a Route 53 alias record
- AWS OIDC authentication for CI/CD deployments

## Project Structure

```text
cloudformation/
├── template.yaml                    # Root stack: all resources, parameters and outputs
├── parameters.json                  # Parameter values for the devl environment
└── stack-config.json                # Stack name, template and parameter file

lambda/
├── inventory-get/index.py           # GET /inventory
├── inventory-post/index.py          # POST /inventory
├── inventory-put/index.py           # PUT /inventory/{coffeeId}
└── inventory-delete/index.py        # DELETE /inventory/{coffeeId}

front-end/
├── src/config.js                    # API_URL: custom-domain base URL
├── src/App.jsx, src/main.jsx        # React entry point
└── package.json                     # react-scripts, axios

seed-data/
├── coffee-inventory.csv             # Sample data
└── csv-to-dynamodb-json.py          # CSV loader (BatchWriteItem)

.github/workflows/
├── ci.yaml                          # Template validation and deployment
├── deploy.yaml                      # Root stack deployment
├── deploy-lambda.yaml               # Lambda deployment
├── deploy-frontend-app.yaml         # Frontend build and Amplify deployment (manual)
└── dynamodb-load.yaml               # Seed data load
```

## Development Commands

### Validate the root template

```bash
cfn-lint cloudformation/template.yaml
aws cloudformation validate-template --template-body file://cloudformation/template.yaml --region us-east-1
```

`cfn-lint` runs without AWS credentials. `validate-template` needs a valid SSO session.

### Check the Lambda handlers compile

```bash
python3 -m py_compile lambda/inventory-*/index.py
find lambda -name __pycache__ -exec rm -rf {} +
```

The handlers import `structured_logging`, `common.dynamodb` and `common.core` from the layer, so they can't run locally without it.

### Frontend

```bash
cd front-end
npm ci
npm start      # dev server
npm run build  # production build into build/
```

## Key Architecture Concepts

### Nested stacks

The root template creates resources through `AWS::CloudFormation::Stack` resources. Each one sets `TemplateURL` to `https://${NestedStacksS3BucketName}.s3.us-east-1.amazonaws.com/<key>/template.yaml`. Nested templates live in separate repositories under `subhamay-bhattacharyya-cfn`. Outputs are read with `!GetAtt <Stack>.Outputs.<Key>`.

Nested stack keys used by the root template:

- `cfn-nested-aws-dynamodb-table`
- `cfn-nested-aws-cloudwatch-log-group`
- `cfn-nested-aws-iam-roles-policies`
- `cfn-nested-aws-lambda-function`
- `cfn-nested-aws-api-gateway-http-api`
- `cfn-nested-aws-api-gateway-http-api-integration`
- `cfn-nested-aws-api-gateway-http-api-stage`
- `cfn-nested-aws-api-gateway-http-api-custom-domain`
- `cfn-aws-nested-acm-dns`
- `cfn-nested-aws-amplify-frontend-deploy`

Changes to a nested template only take effect after the new version is uploaded to the same S3 key. Changing a template in its repository is not enough.

### Stack ordering

- `InventoryCertificate` creates the ACM certificate. It is created with `CreateDnsRecord: "false"`, so only the certificate and its validation records are written.
- `InventoryCustomDomain` depends on `InventoryHttpApiStage` (so the `v1` stage exists), and it takes the certificate ARN from `InventoryCertificate`. It creates the alias A record.
- The integration stacks pass `StageName: !Ref StageName`, because their `HelloUrl` outputs are built from that value.

### Stage and custom domain

The HTTP API stage is `v1`, set by the `StageName` parameter. The custom domain maps to that stage with no path key, so the stage is **not** part of the path on the custom domain:

- Custom domain: `https://<SubDomainName>.<Environment>.<BaseDomainName><route>`, for example `/inventory`
- Default endpoint: `https://<api-id>.execute-api.<region>.amazonaws.com/v1<route>`

`InventoryCustomDomain` and the certificate both build the domain name from `CustomDomainSubDomainName`, `Environment` and `CustomDomainBaseDomainName`. Changing the domain pattern means changing it in both the root template and the nested custom-domain template.

### Parameter conventions

- Defaults in `template.yaml` describe the current environment. `parameters.json` holds the values used for deployment.
- Parameters are grouped in the `AWS::CloudFormation::Interface` metadata. Add new parameters to a group.
- `Boto3CommonLayerArn` is an `AWS::SSM::Parameter::Value<String>`. The SSM name is `/shared/boto3_common_library`, and CloudFormation resolves it at deploy time.

### Logical IDs and physical names

Logical IDs don't include the environment, because each environment is deployed as its own root stack. The environment appears only in physical names: the domain, stack tags and Amplify app name.

## Lambda Conventions

Every handler follows the same pattern:

- `KEY_ATTRIBUTE = "coffeeId"` is the only place the partition key name is set.
- `DYNAMODB_TABLE_NAME` comes from the JSON in the `CUSTOM` environment variable, read at module load.
- Handlers use `@inject_lambda_context` from `structured_logging`. Keep the second argument named `_context` unless the handler uses it; this avoids pylint's unused-argument warning.
- Responses use `_response(status, body)`, which sets CORS headers and serialises DynamoDB `Decimal` values with `_json_default`.
- Request bodies are parsed with `json.loads(..., parse_float=Decimal)`, because the DynamoDB resource rejects floats.
- The layer's `common.dynamodb.get_item(table, key)` takes plain Python values for the key, not typed `{"S": ...}` values.
- `ValueError` returns 400, and any other exception is logged and returns 500.

### Current state of the handlers

- **GET** returns the attributes marked `True` in `ATTRIBUTES_TO_FETCH`.
- **POST**, **PUT** and **DELETE** use the same GET-style read logic and only differ in their write calls, as described in the README. Check each handler before relying on it.

## Frontend Conventions

- `front-end/src/config.js` exports `API_URL`, the custom-domain base URL with no stage. Build routes by appending them, for example `${API_URL}/inventory`.
- The app uses `react-scripts`. Don't add Vite config files, since the build doesn't use them.

## Things That Commonly Go Wrong

- **Route 53 `403` during certificate creation:** the hosted zone is in another account, or the deploying role can't write to it. Check `CustomDomainHostedZoneId` first.
- **Custom-domain mapping fails:** the `StageName` used by the custom-domain stack doesn't match a stage on the API. The custom-domain stack must receive `StageName: !Ref StageName`.
- **`404` on the custom domain with `/v1` in the path:** the stage is not part of the custom-domain path. Use `/inventory`.
- **Lambda `No module named 'util'` or `structured_logging`:** the layer doesn't contain the package. The layer's packages must be named with underscores, under `python/`.
- **Layer DynamoDB calls fail with a key error:** the key must be `coffeeId`, the table's partition key. The old `util` package used `"term"`.
- **Parameter store name mismatch:** the layer repository README publishes `/shared/boto3_common_py312`, but the root template reads `/shared/boto3_common_library`. Confirm which name the layer actually writes.

## Deployment

1. Upload the nested templates to `NestedStacksS3BucketName` under the keys listed above.
2. Publish the boto3 common layer and store its ARN in SSM at `/shared/boto3_common_library`.
3. Deploy the root stack with `cloudformation/parameters.json`. Use `--capabilities CAPABILITY_NAMED_IAM`.
4. Check the outputs, then deploy the frontend with `deploy-frontend-app.yaml`.

## AWS Credentials

- Use an SSO profile for local AWS commands. The default profile may have expired credentials.
- GitHub environment variables for CI: `AWS_REGION`, `AWS_ACCOUNT_ID`, `OIDC_ROLE_NAME`, `CFN_TEMPLATES_S3_BUCKET`.
- The CI workflows use OIDC through `aws-actions/configure-aws-credentials`. The GitHub OIDC provider must trust the role.

## Conventional Commits

Use conventional commit messages:

- `feat: add support for X`
- `fix: correct behavior of Y`
- `chore: update dependencies`
- `docs: clarify README`

Feature branches follow `{type}/CFN-{issue-number}-{slug}`, for example `feature/CFN-42-add-encryption`.

## Dev Container

- Node.js 20
- GitHub Copilot extension

Use via VS Code: `code --remote-container-url <repo-url>`
