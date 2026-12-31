from django.contrib import admin
from .models import (
    Staff, Role, StaffRole, Specialty, StaffSpecialty, Certification,
    CertificationDependency, StaffCertification, ContractType, Contract,
    AbsenceType, Absence, Preference, Service, CareUnit, ServiceStatus,
    StaffServiceAssignment, PatientLoad, StaffLoan, ShiftType, Shift,
    ShiftRequiredCertification, ShiftAssignment, Rule
)

admin.site.register(Staff)
admin.site.register(Role)
admin.site.register(StaffRole)
admin.site.register(Specialty)
admin.site.register(StaffSpecialty)
admin.site.register(Certification)
admin.site.register(CertificationDependency)
admin.site.register(StaffCertification)
admin.site.register(ContractType)
admin.site.register(Contract)
admin.site.register(AbsenceType)
admin.site.register(Absence)
admin.site.register(Preference)
admin.site.register(Service)
admin.site.register(CareUnit)
admin.site.register(ServiceStatus)
admin.site.register(StaffServiceAssignment)
admin.site.register(PatientLoad)
admin.site.register(StaffLoan)
admin.site.register(ShiftType)
admin.site.register(Shift)
admin.site.register(ShiftRequiredCertification)
admin.site.register(ShiftAssignment)
admin.site.register(Rule)
