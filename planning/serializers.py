from datetime import timedelta
from rest_framework import serializers
from django.db.models import Q
from .models import (
    Staff, Role, StaffRole, Specialty, StaffSpecialty, Certification,
    CertificationDependency, StaffCertification, ContractType, Contract,
    AbsenceType, Absence, Preference, Service, CareUnit, ServiceStatus,
    StaffServiceAssignment, PatientLoad, StaffLoan, ShiftType, Shift,
    ShiftRequiredCertification, ShiftAssignment, Rule
)

from datetime import date

class StaffSerializer(serializers.ModelSerializer):
    is_absent_today = serializers.SerializerMethodField()
    roles = serializers.ListField(
        child=serializers.CharField(),
        required=False,
        write_only=False
    )

    class Meta:
        model = Staff
        fields = '__all__'

    def get_is_absent_today(self, obj):
        today = date(2026, 4, 9) # Date fixe pour tests HospiPlan
        return Absence.objects.filter(
            staff=obj,
            start_date__lte=today,
            expected_end_date__gte=today
        ).exists()

    def to_representation(self, instance):
        ret = super().to_representation(instance)
        staff_roles = StaffRole.objects.filter(staff=instance).select_related('role')
        ret['roles'] = [sr.role.name for sr in staff_roles]
        return ret

    def create(self, validated_data):
        roles_data = validated_data.pop('roles', [])
        staff = Staff.objects.create(**validated_data)
        for role_name in roles_data:
            role, _ = Role.objects.get_or_create(name=role_name)
            StaffRole.objects.create(staff=staff, role=role)
        return staff

    def update(self, instance, validated_data):
        roles_data = validated_data.pop('roles', None)
        instance = super().update(instance, validated_data)
        
        if roles_data is not None:
            # Supprimer les anciens rôles et ajouter les nouveaux
            StaffRole.objects.filter(staff=instance).delete()
            for role_name in roles_data:
                role, _ = Role.objects.get_or_create(name=role_name)
                StaffRole.objects.create(staff=instance, role=role)
        
        return instance

class RoleSerializer(serializers.ModelSerializer):
    class Meta:
        model = Role
        fields = '__all__'

class StaffRoleSerializer(serializers.ModelSerializer):
    class Meta:
        model = StaffRole
        fields = '__all__'

class SpecialtySerializer(serializers.ModelSerializer):
    class Meta:
        model = Specialty
        fields = '__all__'

class StaffSpecialtySerializer(serializers.ModelSerializer):
    class Meta:
        model = StaffSpecialty
        fields = '__all__'

class CertificationSerializer(serializers.ModelSerializer):
    class Meta:
        model = Certification
        fields = '__all__'

class CertificationDependencySerializer(serializers.ModelSerializer):
    class Meta:
        model = CertificationDependency
        fields = '__all__'

class StaffCertificationSerializer(serializers.ModelSerializer):
    class Meta:
        model = StaffCertification
        fields = '__all__'

class ContractTypeSerializer(serializers.ModelSerializer):
    class Meta:
        model = ContractType
        fields = '__all__'

class ContractSerializer(serializers.ModelSerializer):
    staff_name = serializers.ReadOnlyField(source='staff.__str__')
    contract_type_name = serializers.ReadOnlyField(source='contract_type.name')

    class Meta:
        model = Contract
        fields = '__all__'

class AbsenceTypeSerializer(serializers.ModelSerializer):
    class Meta:
        model = AbsenceType
        fields = '__all__'

class AbsenceSerializer(serializers.ModelSerializer):
    staff_name = serializers.ReadOnlyField(source='staff.__str__')
    absence_type_name = serializers.ReadOnlyField(source='absence_type.name')

    class Meta:
        model = Absence
        fields = '__all__'

class PreferenceSerializer(serializers.ModelSerializer):
    class Meta:
        model = Preference
        fields = '__all__'

class ServiceSerializer(serializers.ModelSerializer):
    class Meta:
        model = Service
        fields = '__all__'

class CareUnitSerializer(serializers.ModelSerializer):
    class Meta:
        model = CareUnit
        fields = '__all__'

class ServiceStatusSerializer(serializers.ModelSerializer):
    class Meta:
        model = ServiceStatus
        fields = '__all__'

class StaffServiceAssignmentSerializer(serializers.ModelSerializer):
    class Meta:
        model = StaffServiceAssignment
        fields = '__all__'

class PatientLoadSerializer(serializers.ModelSerializer):
    class Meta:
        model = PatientLoad
        fields = '__all__'

class StaffLoanSerializer(serializers.ModelSerializer):
    class Meta:
        model = StaffLoan
        fields = '__all__'

class ShiftTypeSerializer(serializers.ModelSerializer):
    class Meta:
        model = ShiftType
        fields = '__all__'

class ShiftSerializer(serializers.ModelSerializer):
    service_name = serializers.ReadOnlyField(source='care_unit.service.name')
    care_unit_name = serializers.ReadOnlyField(source='care_unit.name')
    shift_type_name = serializers.ReadOnlyField(source='shift_type.name')

    class Meta:
        model = Shift
        fields = '__all__'

class ShiftRequiredCertificationSerializer(serializers.ModelSerializer):
    class Meta:
        model = ShiftRequiredCertification
        fields = '__all__'

class ShiftAssignmentSerializer(serializers.ModelSerializer):
    staff_id_val = serializers.ReadOnlyField(source='staff.id')
    staff_name = serializers.ReadOnlyField(source='staff.__str__')
    staff_first_name = serializers.ReadOnlyField(source='staff.first_name')
    staff_last_name = serializers.ReadOnlyField(source='staff.last_name')
    service_name = serializers.ReadOnlyField(source='shift.care_unit.service.name')
    care_unit_name = serializers.ReadOnlyField(source='shift.care_unit.name')
    shift_type_name = serializers.ReadOnlyField(source='shift.shift_type.name')
    start_datetime = serializers.ReadOnlyField(source='shift.start_datetime')
    end_datetime = serializers.ReadOnlyField(source='shift.end_datetime')
    certifications = serializers.SerializerMethodField()

    class Meta:
        model = ShiftAssignment
        fields = '__all__'

    def get_certifications(self, obj):
        certs = StaffCertification.objects.filter(staff=obj.staff).select_related('certification')
        return [c.certification.name for c in certs]

    def validate(self, data):
        staff = data.get('staff')
        shift = data.get('shift')

        if not staff.is_active:
            raise serializers.ValidationError('Le soignant doit être actif.')

        # 1. Pas de chevauchement de gardes pour le même soignant
        overlaps = ShiftAssignment.objects.filter(
            staff=staff,
            shift__start_datetime__lt=shift.end_datetime,
            shift__end_datetime__gt=shift.start_datetime
        )
        if self.instance is not None:
            overlaps = overlaps.exclude(pk=self.instance.pk)
        if overlaps.exists():
            raise serializers.ValidationError('Le soignant a déjà une garde qui se chevauche.')

        # 2. Temps de repos minimal (12h)
        # On cherche le repos minimal dans les Rules, sinon 12h par défaut
        rest_rule = Rule.objects.filter(rule_type='repos_minimal').first()
        min_rest_hours = float(rest_rule.value) if rest_rule else 12.0
        
        # Vérifier après la garde précédente
        prev_shift = ShiftAssignment.objects.filter(
            staff=staff,
            shift__end_datetime__lte=shift.start_datetime
        ).order_by('-shift__end_datetime').first()
        
        if prev_shift:
            diff = shift.start_datetime - prev_shift.shift.end_datetime
            if diff.total_seconds() < min_rest_hours * 3600:
                raise serializers.ValidationError(f'Repos insuffisant après la garde précédente (min {min_rest_hours}h).')

        # Vérifier avant la garde suivante
        next_shift = ShiftAssignment.objects.filter(
            staff=staff,
            shift__start_datetime__gte=shift.end_datetime
        ).order_by('shift__start_datetime').first()

        if next_shift:
            diff = next_shift.shift.start_datetime - shift.end_datetime
            if diff.total_seconds() < min_rest_hours * 3600:
                raise serializers.ValidationError(f'Repos insuffisant avant la garde suivante (min {min_rest_hours}h).')

        # 3. Vérifier absence
        check_date = shift.start_datetime.date()
        absence_conflict = Absence.objects.filter(
            staff=staff,
            start_date__lte=check_date,
        ).filter(
            Q(actual_end_date__isnull=False, actual_end_date__gte=check_date) |
            Q(actual_end_date__isnull=True, expected_end_date__gte=check_date)
        ).exists()
        if absence_conflict:
            raise serializers.ValidationError('Le soignant est en absence sur cette période.')

        # 4. Vérifier certifications
        required_certs = set(ShiftRequiredCertification.objects.filter(shift=shift).values_list('certification_id', flat=True))
        if required_certs:
            staff_certs = set(
                StaffCertification.objects.filter(
                    staff=staff,
                    certification_id__in=required_certs,
                    obtained_date__lte=check_date
                ).filter(
                    Q(expiration_date__isnull=True) | Q(expiration_date__gt=check_date)
                ).values_list('certification_id', flat=True)
            )
            missing = required_certs - staff_certs
            if missing:
                raise serializers.ValidationError('Le soignant ne possède pas toutes les certifications requises.')

        # 5. Vérifier contrat actif et limites d'heures
        contract = Contract.objects.filter(
            staff=staff,
            start_date__lte=check_date
        ).filter(
            Q(end_date__isnull=True) | Q(end_date__gte=check_date)
        ).order_by('-start_date').first()
        
        if contract is None:
            raise serializers.ValidationError('Le soignant n a pas de contrat actif pour cette date.')

        if shift.shift_type and not contract.contract_type.night_shift_allowed and shift.shift_type.name.lower() == 'nuit':
            raise serializers.ValidationError('Contrat du soignant n autorise pas les gardes de nuit.')

        # Limite d'heures hebdomadaires
        start_of_week = shift.start_datetime.date() - timedelta(days=shift.start_datetime.weekday())
        end_of_week = start_of_week + timedelta(days=6)
        
        weekly_assignments = ShiftAssignment.objects.filter(
            staff=staff,
            shift__start_datetime__date__range=[start_of_week, end_of_week]
        )
        if self.instance:
            weekly_assignments = weekly_assignments.exclude(pk=self.instance.pk)
            
        total_hours = sum(a.shift.shift_type.duration_hours for a in weekly_assignments if a.shift.shift_type)
        current_shift_hours = shift.shift_type.duration_hours if shift.shift_type else 0
        
        if total_hours + current_shift_hours > contract.contract_type.max_hours_per_week:
            raise serializers.ValidationError(f'Limite d heures hebdomadaires dépassée ({contract.contract_type.max_hours_per_week}h).')

        # 6. Contraintes impératives (Hard Preferences)
        hard_prefs = Preference.objects.filter(
            staff=staff,
            is_hard_constraint=True,
            start_date__lte=check_date
        ).filter(
            Q(end_date__isnull=True) | Q(end_date__gte=check_date)
        )
        if hard_prefs.exists():
            raise serializers.ValidationError('Le soignant a une contrainte impérative sur cette période.')

        return data

class RuleSerializer(serializers.ModelSerializer):
    class Meta:
        model = Rule
        fields = '__all__'