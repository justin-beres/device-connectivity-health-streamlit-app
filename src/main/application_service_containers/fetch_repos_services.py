# /src/main/application_service_containers/fetch_repos_service.py

# --- DEVICE

from src.application.services.sensing.get_device_admin_service import (
    FetchDeviceAdminService
)

# --- TENANT

from src.application.services.tenant.get_tenant_service import (
    FetchTenantAdminService,
)

"""
# --- PAYER

from src.application.services.payer.get_payer_profile_service import (
    FetchPayerProfileService,
)

from src.application.services.payer.get_patient_payer_service import (
    FetchPatientPayerProfileService
)

# --- PROVIDER

from src.application.services.provider.get_provider_profile_service import (
    FetchProviderProfileService,
)

# --- DIAGNOSIS

from src.application.services.care.get_diagnosis_definition_service import (
    FetchDiagnosisDefinitionService
)

# --- RESIDENT

from src.application.services.resident.get_patient_diagnosis_service import (
    FetchPatientDiagnosisService
)

from src.application.services.resident.get_resident_contacts_service import (
    FetchResidentContactsService
)

from src.application.services.resident.get_resident_profile_service import (
    FetchResidentProfileService,
)

# --- RTM

from src.application.services.care.get_rtm_service import (
    FetchRtmNecessityService,
    FetchRtmEnrollmentService,
)

# --- TREATMENT

from src.application.services.care.get_treatment_service import (
    FetchTreatmentPlanService,
    FetchTherapeuticGoalService,
    FetchTreatmentMonitoringParameterService,
    FetchTreatmentInterventionService,
    FetchTreatmentPlanReviewService,
)
"""

# --- INFRASTRUCTURE ADAPTERS

from src.main.compose_root_infrastructure import InfrastructureContainer


# --- ASSIGN REPOSITORIES

class FetchRepositoryService:
    def __init__(
            self,
            infrastructure: InfrastructureContainer,
    ):
        self._infrastructure = infrastructure
        self._device_repos = infrastructure.device_admin_repository
        self._sensing_repos = infrastructure.sensing_repositories
        self._tenant_repos = infrastructure.tenant_repository

    # --- DEVICE

    def fetch_device_admin_service(self):
        return FetchDeviceAdminService(
            device_admin_repository=self._device_repos.device_admin_profile_repository
        )

    # --- DIAGNOSIS

    # --- TENANT

    def fetch_tenant_admin_service(self):
        return FetchTenantAdminService(
            tenant_repository=self._tenant_repos.tenant_profile_repository,
        )

