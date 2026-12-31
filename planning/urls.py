from django.urls import path, include
from django.contrib.auth import views as auth_views
from rest_framework.routers import DefaultRouter
from .views import (
    HomeView, ManagementView, AvailableStaffView, GeneratePlanningView, CommitPlanningView, ClearAllPlanningView, StaffViewSet, RoleViewSet, StaffRoleViewSet, SpecialtyViewSet,
    StaffSpecialtyViewSet, CertificationViewSet, CertificationDependencyViewSet,
    StaffCertificationViewSet, ContractTypeViewSet, ContractViewSet,
    AbsenceTypeViewSet, AbsenceViewSet, PreferenceViewSet, ServiceViewSet,
    CareUnitViewSet, ServiceStatusViewSet, StaffServiceAssignmentViewSet,
    PatientLoadViewSet, StaffLoanViewSet, ShiftTypeViewSet, ShiftViewSet,
    ShiftRequiredCertificationViewSet, ShiftAssignmentViewSet, RuleViewSet
)

router = DefaultRouter()
router.register(r'staff', StaffViewSet)
router.register(r'roles', RoleViewSet)
router.register(r'staff-roles', StaffRoleViewSet)
router.register(r'specialties', SpecialtyViewSet)
router.register(r'staff-specialties', StaffSpecialtyViewSet)
router.register(r'certifications', CertificationViewSet)
router.register(r'certification-dependencies', CertificationDependencyViewSet)
router.register(r'staff-certifications', StaffCertificationViewSet)
router.register(r'contract-types', ContractTypeViewSet)
router.register(r'contracts', ContractViewSet)
router.register(r'absence-types', AbsenceTypeViewSet)
router.register(r'absences', AbsenceViewSet)
router.register(r'preferences', PreferenceViewSet)
router.register(r'services', ServiceViewSet)
router.register(r'care-units', CareUnitViewSet)
router.register(r'service-statuses', ServiceStatusViewSet)
router.register(r'staff-service-assignments', StaffServiceAssignmentViewSet)
router.register(r'patient-loads', PatientLoadViewSet)
router.register(r'staff-loans', StaffLoanViewSet)
router.register(r'shift-types', ShiftTypeViewSet)
router.register(r'shifts', ShiftViewSet)
router.register(r'shift-required-certifications', ShiftRequiredCertificationViewSet)
router.register(r'shift-assignments', ShiftAssignmentViewSet)
router.register(r'rules', RuleViewSet)

api_patterns = [
    path('available-staff/', AvailableStaffView.as_view(), name='available-staff'),
    path('planning/generate/', GeneratePlanningView.as_view(), name='generate-planning'),
    path('planning/commit/', CommitPlanningView.as_view(), name='commit-planning'),
    path('planning/clear-all/', ClearAllPlanningView.as_view(), name='clear-all-planning'),
    path('', include(router.urls)),
]

urlpatterns = [
    path('', HomeView.as_view(), name='home'),
    path('login/', auth_views.LoginView.as_view(template_name='planning/login.html'), name='login'),
    path('logout/', auth_views.LogoutView.as_view(next_page='login'), name='logout'),
    path('home/', HomeView.as_view(), name='home_alias'),
    path('manage/', ManagementView.as_view(), name='manage'),
    path('api/', include(api_patterns)),
]