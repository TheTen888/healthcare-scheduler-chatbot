#!/bin/bash
# =============================================================================
# GOOGLE CLOUD RUN DEPLOYMENT SCRIPT
# Healthcare Provider Scheduling Application
# =============================================================================
#
# This script automates the deployment of the application to Google Cloud Run
# with Cloud SQL (PostgreSQL) database connection.
#
# Prerequisites:
#   1. Google Cloud SDK (gcloud) installed and configured
#   2. Docker installed (for local testing)
#   3. A GCP project with billing enabled
#   4. Cloud SQL instance created (PostgreSQL)
#   5. Required APIs enabled (see enable_apis function)
#
# Usage:
#   ./deploy_to_gcp.sh [command]
#
# Commands:
#   setup     - Enable required APIs and set up permissions (run once)
#   build     - Build and push container image only
#   deploy    - Deploy to Cloud Run (includes build)
#   full      - Full setup + deploy (first time deployment)
#   status    - Check deployment status
#   logs      - View Cloud Run logs
#   delete    - Delete the Cloud Run service
#
# =============================================================================

set -e  # Exit on any error

# =============================================================================
# CONFIGURATION - MODIFY THESE VALUES FOR YOUR PROJECT
# =============================================================================

# GCP Project Settings
PROJECT_ID="bluestone-claude"          # Your GCP project ID
REGION="us-central1"                       # Deployment region
SERVICE_NAME="healthcare-scheduler"        # Cloud Run service name

# Cloud SQL Settings
INSTANCE_NAME="healthcare-db"              # Cloud SQL instance name
DB_NAME="healthcare_scheduling"            # Database name
DB_USER="postgres"                         # Database username

# Application Settings
# IMPORTANT: Change these secrets before deploying!
SECRET_KEY="319ecee6d12d6679827394452adde1c707e6847a10fe4f5f468de624be4dfd3c"
JWT_SECRET_KEY="9b4cac4bb970fe8f8455b14e7d2d289cb7252125798e263caf7d291de4d0a7ab"

# Container Registry
IMAGE_NAME="gcr.io/${PROJECT_ID}/${SERVICE_NAME}"

# Cloud Run Settings
MEMORY="1Gi"                               # Memory allocation
CPU="1"                                    # CPU allocation
MIN_INSTANCES="0"                          # Minimum instances (0 = scale to zero)
MAX_INSTANCES="10"                         # Maximum instances
CONCURRENCY="80"                           # Max concurrent requests per instance
TIMEOUT="300"                              # Request timeout in seconds

# =============================================================================
# HELPER FUNCTIONS
# =============================================================================

# Colors for output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m' # No Color

log_info() {
    echo -e "${BLUE}[INFO]${NC} $1"
}

log_success() {
    echo -e "${GREEN}[SUCCESS]${NC} $1"
}

log_warning() {
    echo -e "${YELLOW}[WARNING]${NC} $1"
}

log_error() {
    echo -e "${RED}[ERROR]${NC} $1"
}

check_prerequisites() {
    log_info "Checking prerequisites..."

    # Check if gcloud is installed
    if ! command -v gcloud &> /dev/null; then
        log_error "gcloud CLI is not installed. Please install Google Cloud SDK."
        exit 1
    fi

    # Check if user is authenticated
    if ! gcloud auth list --filter=status:ACTIVE --format="value(account)" | grep -q "@"; then
        log_error "Not authenticated with gcloud. Run: gcloud auth login"
        exit 1
    fi

    # Check if project is set
    if [ "$PROJECT_ID" == "your-gcp-project-id" ]; then
        log_error "Please update PROJECT_ID in this script with your GCP project ID."
        exit 1
    fi

    # Set the project
    gcloud config set project "$PROJECT_ID"

    log_success "Prerequisites check passed."
}

# =============================================================================
# SETUP FUNCTIONS
# =============================================================================

enable_apis() {
    log_info "Enabling required GCP APIs..."

    apis=(
        "cloudbuild.googleapis.com"
        "run.googleapis.com"
        "sqladmin.googleapis.com"
        "secretmanager.googleapis.com"
        "containerregistry.googleapis.com"
    )

    for api in "${apis[@]}"; do
        log_info "  Enabling $api..."
        gcloud services enable "$api" --quiet
    done

    log_success "All required APIs enabled."
}

setup_permissions() {
    log_info "Setting up IAM permissions..."

    # Get the Cloud Run service account
    PROJECT_NUMBER=$(gcloud projects describe "$PROJECT_ID" --format="value(projectNumber)")
    SERVICE_ACCOUNT="${PROJECT_NUMBER}-compute@developer.gserviceaccount.com"

    log_info "Service account: $SERVICE_ACCOUNT"

    # Grant Cloud SQL Client role
    log_info "Granting Cloud SQL Client role..."
    gcloud projects add-iam-policy-binding "$PROJECT_ID" \
        --member="serviceAccount:${SERVICE_ACCOUNT}" \
        --role="roles/cloudsql.client" \
        --quiet

    # Grant Secret Manager access (if using Secret Manager)
    log_info "Granting Secret Manager access..."
    gcloud projects add-iam-policy-binding "$PROJECT_ID" \
        --member="serviceAccount:${SERVICE_ACCOUNT}" \
        --role="roles/secretmanager.secretAccessor" \
        --quiet

    log_success "IAM permissions configured."
}

create_cloud_sql_instance() {
    log_info "Checking Cloud SQL instance..."

    # Check if instance exists
    if gcloud sql instances describe "$INSTANCE_NAME" --project="$PROJECT_ID" &> /dev/null; then
        log_info "Cloud SQL instance '$INSTANCE_NAME' already exists."
    else
        log_warning "Cloud SQL instance '$INSTANCE_NAME' not found."
        log_info "Creating Cloud SQL instance (this may take several minutes)..."

        gcloud sql instances create "$INSTANCE_NAME" \
            --database-version=POSTGRES_15 \
            --tier=db-f1-micro \
            --region="$REGION" \
            --storage-type=SSD \
            --storage-size=10GB \
            --backup-start-time=03:00 \
            --availability-type=zonal \
            --project="$PROJECT_ID"

        log_success "Cloud SQL instance created."

        # Create the database
        log_info "Creating database '$DB_NAME'..."
        gcloud sql databases create "$DB_NAME" \
            --instance="$INSTANCE_NAME" \
            --project="$PROJECT_ID"

        log_success "Database created."

        # Set the postgres user password
        log_warning "Please set a password for the database user."
        log_info "Run: gcloud sql users set-password $DB_USER --instance=$INSTANCE_NAME --prompt-for-password"
    fi
}

# =============================================================================
# BUILD FUNCTIONS
# =============================================================================

build_and_push() {
    log_info "Building and pushing container image..."
    log_info "Image: $IMAGE_NAME"

    # Use Cloud Build to build and push the image
    gcloud builds submit \
        --tag "$IMAGE_NAME" \
        --project "$PROJECT_ID" \
        --timeout=1200s

    log_success "Container image built and pushed successfully."
}

# =============================================================================
# DEPLOY FUNCTIONS
# =============================================================================

deploy_to_cloud_run() {
    log_info "Deploying to Cloud Run..."

    # Cloud SQL connection name
    CLOUDSQL_CONNECTION="${PROJECT_ID}:${REGION}:${INSTANCE_NAME}"

    log_info "Service: $SERVICE_NAME"
    log_info "Region: $REGION"
    log_info "Cloud SQL: $CLOUDSQL_CONNECTION"

    # Deploy to Cloud Run
    gcloud run deploy "$SERVICE_NAME" \
        --image "$IMAGE_NAME" \
        --region "$REGION" \
        --platform managed \
        --allow-unauthenticated \
        --add-cloudsql-instances="$CLOUDSQL_CONNECTION" \
        --memory "$MEMORY" \
        --cpu "$CPU" \
        --min-instances "$MIN_INSTANCES" \
        --max-instances "$MAX_INSTANCES" \
        --concurrency "$CONCURRENCY" \
        --timeout "$TIMEOUT" \
        --set-env-vars "FLASK_ENV=production" \
        --set-env-vars "SECRET_KEY=${SECRET_KEY}" \
        --set-env-vars "JWT_SECRET_KEY=${JWT_SECRET_KEY}" \
        --set-env-vars "CLOUDSQL_CONNECTION_NAME=${CLOUDSQL_CONNECTION}" \
        --set-env-vars "DB_USER=${DB_USER}" \
        --set-env-vars "DB_NAME=${DB_NAME}" \
        --project "$PROJECT_ID"

    log_success "Deployment complete!"

    # Get the service URL
    SERVICE_URL=$(gcloud run services describe "$SERVICE_NAME" \
        --region "$REGION" \
        --project "$PROJECT_ID" \
        --format="value(status.url)")

    echo ""
    echo "=============================================="
    log_success "Application deployed successfully!"
    echo "=============================================="
    echo ""
    echo "Service URL: $SERVICE_URL"
    echo ""
    echo "IMPORTANT: Don't forget to set your database password!"
    echo "Run: gcloud sql users set-password $DB_USER --instance=$INSTANCE_NAME --prompt-for-password"
    echo ""
    echo "Then set the DB_PASS environment variable:"
    echo "gcloud run services update $SERVICE_NAME --region=$REGION --set-env-vars DB_PASS=your_password"
    echo ""
}

# =============================================================================
# UTILITY FUNCTIONS
# =============================================================================

check_status() {
    log_info "Checking deployment status..."

    gcloud run services describe "$SERVICE_NAME" \
        --region "$REGION" \
        --project "$PROJECT_ID" \
        --format="table(status.url, status.conditions.type, status.conditions.status)"
}

view_logs() {
    log_info "Fetching Cloud Run logs..."

    gcloud run services logs read "$SERVICE_NAME" \
        --region "$REGION" \
        --project "$PROJECT_ID" \
        --limit=50
}

delete_service() {
    log_warning "This will delete the Cloud Run service '$SERVICE_NAME'."
    read -p "Are you sure? (y/N) " -n 1 -r
    echo

    if [[ $REPLY =~ ^[Yy]$ ]]; then
        log_info "Deleting Cloud Run service..."
        gcloud run services delete "$SERVICE_NAME" \
            --region "$REGION" \
            --project "$PROJECT_ID" \
            --quiet
        log_success "Service deleted."
    else
        log_info "Deletion cancelled."
    fi
}

show_help() {
    echo "Healthcare Scheduler - GCP Deployment Script"
    echo ""
    echo "Usage: $0 [command]"
    echo ""
    echo "Commands:"
    echo "  setup     Enable required APIs and set up permissions (run once)"
    echo "  build     Build and push container image only"
    echo "  deploy    Deploy to Cloud Run (includes build)"
    echo "  full      Full setup + deploy (first time deployment)"
    echo "  status    Check deployment status"
    echo "  logs      View Cloud Run logs"
    echo "  delete    Delete the Cloud Run service"
    echo "  help      Show this help message"
    echo ""
    echo "Before deploying, update the configuration variables at the top of this script:"
    echo "  - PROJECT_ID: Your GCP project ID"
    echo "  - REGION: Deployment region (default: us-central1)"
    echo "  - INSTANCE_NAME: Cloud SQL instance name"
    echo "  - SECRET_KEY: Application secret key"
    echo "  - JWT_SECRET_KEY: JWT secret key"
    echo ""
}

# =============================================================================
# MAIN SCRIPT
# =============================================================================

main() {
    echo "=============================================="
    echo "Healthcare Scheduler - GCP Deployment"
    echo "=============================================="
    echo ""

    case "${1:-help}" in
        setup)
            check_prerequisites
            enable_apis
            setup_permissions
            create_cloud_sql_instance
            ;;
        build)
            check_prerequisites
            build_and_push
            ;;
        deploy)
            check_prerequisites
            build_and_push
            deploy_to_cloud_run
            ;;
        full)
            check_prerequisites
            enable_apis
            setup_permissions
            create_cloud_sql_instance
            build_and_push
            deploy_to_cloud_run
            ;;
        status)
            check_prerequisites
            check_status
            ;;
        logs)
            check_prerequisites
            view_logs
            ;;
        delete)
            check_prerequisites
            delete_service
            ;;
        help|--help|-h)
            show_help
            ;;
        *)
            log_error "Unknown command: $1"
            show_help
            exit 1
            ;;
    esac
}

# Run main function with all arguments
main "$@"
