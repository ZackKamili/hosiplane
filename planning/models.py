from django.db import models
from django.contrib.auth.models import User

# --- TABLES TECHNIQUES DJANGO ---

class AuthGroup(models.Model):
    name = models.CharField(unique=True, max_length=150)
    class Meta:
        managed = False
        db_table = 'auth_group'

class AuthUser(models.Model):
    password = models.CharField(max_length=128)
    last_login = models.DateTimeField(blank=True, null=True)
    is_superuser = models.BooleanField()
    username = models.CharField(unique=True, max_length=150)
    last_name = models.CharField(max_length=150)
    email = models.CharField(max_length=254)
    is_staff = models.BooleanField()
    is_active = models.BooleanField()
    date_joined = models.DateTimeField()
    first_name = models.CharField(max_length=150)
    class Meta:
        managed = False
        db_table = 'auth_user'

# --- TABLES MÉTIER (HOSPIPLAN) ---

class Staff(models.Model):
    id = models.AutoField(primary_key=True)
    user = models.OneToOneField(User, on_delete=models.CASCADE, null=True, blank=True, related_name='staff_profile')
    first_name = models.CharField(max_length=100)
    last_name = models.CharField(max_length=100)
    email = models.CharField(max_length=255, unique=True)
    phone = models.CharField(max_length=20, blank=True, null=True)
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        managed = True
        db_table = 'staff'
    
    def __str__(self):
        return f"{self.first_name} {self.last_name}"

class Role(models.Model):
    id = models.AutoField(primary_key=True)
    name = models.CharField(max_length=100, unique=True)

    class Meta:
        managed = True
        db_table = 'role'

    def __str__(self):
        return self.name

class StaffRole(models.Model):
    id = models.AutoField(primary_key=True)
    staff = models.ForeignKey(Staff, on_delete=models.CASCADE)
    role = models.ForeignKey(Role, on_delete=models.CASCADE)

    class Meta:
        managed = True
        db_table = 'staff_role'
        unique_together = ('staff', 'role')

class Specialty(models.Model):
    id = models.AutoField(primary_key=True)
    name = models.CharField(max_length=100, unique=True)
    parent = models.ForeignKey('self', on_delete=models.SET_NULL, blank=True, null=True)

    class Meta:
        managed = True
        db_table = 'specialty'

    def __str__(self):
        return self.name

class StaffSpecialty(models.Model):
    staff = models.ForeignKey(Staff, on_delete=models.CASCADE)
    specialty = models.ForeignKey(Specialty, on_delete=models.CASCADE)

    class Meta:
        managed = True
        db_table = 'staff_specialty'
        unique_together = ('staff', 'specialty')

class Certification(models.Model):
    id = models.AutoField(primary_key=True)
    name = models.CharField(max_length=150, unique=True)

    class Meta:
        managed = True
        db_table = 'certification'

    def __str__(self):
        return self.name

class CertificationDependency(models.Model):
    parent_cert = models.ForeignKey(Certification, on_delete=models.CASCADE, related_name='parent_certifications')
    required_cert = models.ForeignKey(Certification, on_delete=models.CASCADE, related_name='required_certifications')

    class Meta:
        managed = True
        db_table = 'certification_dependency'
        unique_together = ('parent_cert', 'required_cert')

class StaffCertification(models.Model):
    id = models.AutoField(primary_key=True)
    staff = models.ForeignKey(Staff, on_delete=models.CASCADE)
    certification = models.ForeignKey(Certification, on_delete=models.CASCADE)
    obtained_date = models.DateField()
    expiration_date = models.DateField(blank=True, null=True)

    class Meta:
        managed = True
        db_table = 'staff_certification'
        unique_together = ('staff', 'certification', 'obtained_date')

class ContractType(models.Model):
    id = models.AutoField(primary_key=True)
    name = models.CharField(max_length=50, unique=True)
    max_hours_per_week = models.IntegerField()
    leave_days_per_year = models.IntegerField(default=0)
    night_shift_allowed = models.BooleanField(default=True)

    class Meta:
        managed = True
        db_table = 'contract_type'

    def __str__(self):
        return self.name

class Contract(models.Model):
    id = models.AutoField(primary_key=True)
    staff = models.ForeignKey(Staff, on_delete=models.CASCADE)
    contract_type = models.ForeignKey(ContractType, on_delete=models.CASCADE)
    start_date = models.DateField()
    end_date = models.DateField(blank=True, null=True)
    workload_percent = models.IntegerField(default=100)

    class Meta:
        managed = True
        db_table = 'contract'

class AbsenceType(models.Model):
    id = models.AutoField(primary_key=True)
    name = models.CharField(max_length=50, unique=True)
    impacts_quota = models.BooleanField(default=True)

    class Meta:
        managed = True
        db_table = 'absence_type'

    def __str__(self):
        return self.name

class Absence(models.Model):
    id = models.AutoField(primary_key=True)
    staff = models.ForeignKey(Staff, on_delete=models.CASCADE)
    absence_type = models.ForeignKey(AbsenceType, on_delete=models.CASCADE)
    start_date = models.DateField()
    expected_end_date = models.DateField()
    actual_end_date = models.DateField(blank=True, null=True)
    is_planned = models.BooleanField(default=True)

    class Meta:
        managed = True
        db_table = 'absence'

class Preference(models.Model):
    id = models.AutoField(primary_key=True)
    staff = models.ForeignKey(Staff, on_delete=models.CASCADE)
    type = models.CharField(max_length=50)
    description = models.TextField(blank=True, null=True)
    is_hard_constraint = models.BooleanField(default=False)
    start_date = models.DateField()
    end_date = models.DateField(blank=True, null=True)

    class Meta:
        managed = True
        db_table = 'preference'

class Service(models.Model):
    id = models.AutoField(primary_key=True)
    name = models.CharField(max_length=100, unique=True)
    manager = models.ForeignKey(Staff, on_delete=models.SET_NULL, blank=True, null=True)
    bed_capacity = models.IntegerField()
    criticality_level = models.IntegerField(default=1, choices=[(1, 'standard'), (2, 'critique'), (3, 'urgence vitale')])

    class Meta:
        managed = True
        db_table = 'service'

    def __str__(self):
        return self.name

class CareUnit(models.Model):
    id = models.AutoField(primary_key=True)
    service = models.ForeignKey(Service, on_delete=models.CASCADE)
    name = models.CharField(max_length=100)

    class Meta:
        managed = True
        db_table = 'care_unit'
        unique_together = ('service', 'name')

    def __str__(self):
        return f"{self.service.name} - {self.name}"

class ServiceStatus(models.Model):
    id = models.AutoField(primary_key=True)
    service = models.ForeignKey(Service, on_delete=models.CASCADE)
    status = models.CharField(max_length=50, choices=[('ouvert', 'ouvert'), ('ferme', 'ferme'), ('sous_effectif', 'sous_effectif')])
    start_date = models.DateField()
    end_date = models.DateField(blank=True, null=True)

    class Meta:
        managed = True
        db_table = 'service_status'

class StaffServiceAssignment(models.Model):
    id = models.AutoField(primary_key=True)
    staff = models.ForeignKey(Staff, on_delete=models.CASCADE)
    service = models.ForeignKey(Service, on_delete=models.CASCADE)
    start_date = models.DateField()
    end_date = models.DateField(blank=True, null=True)

    class Meta:
        managed = True
        db_table = 'staff_service_assignment'

class PatientLoad(models.Model):
    id = models.AutoField(primary_key=True)
    care_unit = models.ForeignKey(CareUnit, on_delete=models.CASCADE)
    date = models.DateField()
    patient_count = models.IntegerField()
    occupancy_rate = models.FloatField(blank=True, null=True)

    class Meta:
        managed = True
        db_table = 'patient_load'
        unique_together = ('care_unit', 'date')

class StaffLoan(models.Model):
    id = models.AutoField(primary_key=True)
    staff = models.ForeignKey(Staff, on_delete=models.CASCADE)
    from_service = models.ForeignKey(Service, on_delete=models.CASCADE, related_name='loans_from')
    to_service = models.ForeignKey(Service, on_delete=models.CASCADE, related_name='loans_to')
    start_date = models.DateField()
    end_date = models.DateField(blank=True, null=True)

    class Meta:
        managed = True
        db_table = 'staff_loan'

class ShiftType(models.Model):
    id = models.AutoField(primary_key=True)
    name = models.CharField(max_length=50, unique=True)
    duration_hours = models.IntegerField()
    requires_rest_after = models.BooleanField(default=True)

    class Meta:
        managed = True
        db_table = 'shift_type'

    def __str__(self):
        return self.name

class Shift(models.Model):
    id = models.AutoField(primary_key=True)
    care_unit = models.ForeignKey(CareUnit, on_delete=models.CASCADE)
    shift_type = models.ForeignKey(ShiftType, on_delete=models.CASCADE)
    start_datetime = models.DateTimeField()
    end_datetime = models.DateTimeField()
    min_staff = models.IntegerField(default=1)
    max_staff = models.IntegerField(blank=True, null=True)

    class Meta:
        managed = True
        db_table = 'shift'

class ShiftRequiredCertification(models.Model):
    id = models.AutoField(primary_key=True)
    shift = models.ForeignKey(Shift, on_delete=models.CASCADE)
    certification = models.ForeignKey(Certification, on_delete=models.CASCADE)

    class Meta:
        managed = True
        db_table = 'shift_required_certification'
        unique_together = ('shift', 'certification')

class ShiftAssignment(models.Model):
    id = models.AutoField(primary_key=True)
    shift = models.ForeignKey(Shift, on_delete=models.CASCADE)
    staff = models.ForeignKey(Staff, on_delete=models.CASCADE)
    assigned_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        managed = True
        db_table = 'shift_assignment'
        unique_together = ('shift', 'staff')

class Rule(models.Model):
    id = models.AutoField(primary_key=True)
    name = models.CharField(max_length=100)
    description = models.TextField(blank=True, null=True)
    rule_type = models.CharField(max_length=50, unique=True)
    value = models.DecimalField(max_digits=10, decimal_places=2)
    unit = models.CharField(max_length=20, blank=True, null=True)
    valid_from = models.DateField(default=models.functions.Now)
    valid_to = models.DateField(blank=True, null=True)

    class Meta:
        managed = True
        db_table = 'rule'

    def __str__(self):
        return self.name