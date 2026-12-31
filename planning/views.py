from collections import defaultdict
from datetime import timedelta
from django.shortcuts import render
from django.views.generic import TemplateView
from django.db import transaction
from rest_framework import viewsets, status
from rest_framework.views import APIView
from rest_framework.response import Response
from django.utils.dateparse import parse_date
from django.db.models import Q, F
from .models import (
    Staff, Role, StaffRole, Specialty, StaffSpecialty, Certification,
    CertificationDependency, StaffCertification, ContractType, Contract,
    AbsenceType, Absence, Preference, Service, CareUnit, ServiceStatus,
    StaffServiceAssignment, PatientLoad, StaffLoan, ShiftType, Shift,
    ShiftRequiredCertification, ShiftAssignment, Rule
)
from .serializers import (
    StaffSerializer, RoleSerializer, StaffRoleSerializer, SpecialtySerializer,
    StaffSpecialtySerializer, CertificationSerializer, CertificationDependencySerializer,
    StaffCertificationSerializer, ContractTypeSerializer, ContractSerializer,
    AbsenceTypeSerializer, AbsenceSerializer, PreferenceSerializer, ServiceSerializer,
    CareUnitSerializer, ServiceStatusSerializer, StaffServiceAssignmentSerializer,
    PatientLoadSerializer, StaffLoanSerializer, ShiftTypeSerializer, ShiftSerializer,
    ShiftRequiredCertificationSerializer, ShiftAssignmentSerializer, RuleSerializer
)

class StaffViewSet(viewsets.ModelViewSet):
    queryset = Staff.objects.all()
    serializer_class = StaffSerializer

class RoleViewSet(viewsets.ModelViewSet):
    queryset = Role.objects.all()
    serializer_class = RoleSerializer

class StaffRoleViewSet(viewsets.ModelViewSet):
    queryset = StaffRole.objects.all()
    serializer_class = StaffRoleSerializer

class SpecialtyViewSet(viewsets.ModelViewSet):
    queryset = Specialty.objects.all()
    serializer_class = SpecialtySerializer

class StaffSpecialtyViewSet(viewsets.ModelViewSet):
    queryset = StaffSpecialty.objects.all()
    serializer_class = StaffSpecialtySerializer

class CertificationViewSet(viewsets.ModelViewSet):
    queryset = Certification.objects.all()
    serializer_class = CertificationSerializer

class CertificationDependencyViewSet(viewsets.ModelViewSet):
    queryset = CertificationDependency.objects.all()
    serializer_class = CertificationDependencySerializer

class StaffCertificationViewSet(viewsets.ModelViewSet):
    queryset = StaffCertification.objects.all()
    serializer_class = StaffCertificationSerializer

class ContractTypeViewSet(viewsets.ModelViewSet):
    queryset = ContractType.objects.all()
    serializer_class = ContractTypeSerializer

class ContractViewSet(viewsets.ModelViewSet):
    queryset = Contract.objects.all()
    serializer_class = ContractSerializer

class AbsenceTypeViewSet(viewsets.ModelViewSet):
    queryset = AbsenceType.objects.all()
    serializer_class = AbsenceTypeSerializer

class AbsenceViewSet(viewsets.ModelViewSet):
    queryset = Absence.objects.all()
    serializer_class = AbsenceSerializer

class PreferenceViewSet(viewsets.ModelViewSet):
    queryset = Preference.objects.all()
    serializer_class = PreferenceSerializer

class ServiceViewSet(viewsets.ModelViewSet):
    queryset = Service.objects.all()
    serializer_class = ServiceSerializer

class CareUnitViewSet(viewsets.ModelViewSet):
    queryset = CareUnit.objects.all()
    serializer_class = CareUnitSerializer

class ServiceStatusViewSet(viewsets.ModelViewSet):
    queryset = ServiceStatus.objects.all()
    serializer_class = ServiceStatusSerializer

class StaffServiceAssignmentViewSet(viewsets.ModelViewSet):
    queryset = StaffServiceAssignment.objects.all()
    serializer_class = StaffServiceAssignmentSerializer

class PatientLoadViewSet(viewsets.ModelViewSet):
    queryset = PatientLoad.objects.all()
    serializer_class = PatientLoadSerializer

class StaffLoanViewSet(viewsets.ModelViewSet):
    queryset = StaffLoan.objects.all()
    serializer_class = StaffLoanSerializer

class ShiftTypeViewSet(viewsets.ModelViewSet):
    queryset = ShiftType.objects.all()
    serializer_class = ShiftTypeSerializer

class ShiftViewSet(viewsets.ModelViewSet):
    queryset = Shift.objects.all()
    serializer_class = ShiftSerializer

class ShiftRequiredCertificationViewSet(viewsets.ModelViewSet):
    queryset = ShiftRequiredCertification.objects.all()
    serializer_class = ShiftRequiredCertificationSerializer

class ShiftAssignmentViewSet(viewsets.ModelViewSet):
    queryset = ShiftAssignment.objects.all()
    serializer_class = ShiftAssignmentSerializer

class RuleViewSet(viewsets.ModelViewSet):
    queryset = Rule.objects.all()
    serializer_class = RuleSerializer

class AvailableStaffView(APIView):
    def get(self, request):
        shift_id = request.GET.get('shift_id')
        check_date = request.GET.get('check_date')

        if not shift_id or not check_date:
            return Response(
                {'detail': 'shift_id et check_date sont obligatoires (yyyy-mm-dd)'},
                status=status.HTTP_400_BAD_REQUEST
            )

        try:
            check_date = parse_date(check_date)
            if check_date is None:
                raise ValueError
        except ValueError:
            return Response(
                {'detail': 'check_date doit être une date valide yyyy-mm-dd'},
                status=status.HTTP_400_BAD_REQUEST
            )

        try:
            shift = Shift.objects.get(id=shift_id)
        except Shift.DoesNotExist:
            return Response({'detail': 'shift_id non trouvé'}, status=status.HTTP_404_NOT_FOUND)

        required_cert_ids = ShiftRequiredCertification.objects.filter(shift=shift).values_list('certification_id', flat=True)

        # Incompatibilités d'absences
        absent_staff = Absence.objects.filter(
            Q(start_date__lte=check_date) &
            Q(expected_end_date__gte=check_date) | Q(actual_end_date__isnull=False, actual_end_date__gte=check_date)
        ).values_list('staff_id', flat=True)

        # Certifications valides
        valid_staff = StaffCertification.objects.filter(
            certification_id__in=required_cert_ids,
            obtained_date__lte=check_date
        ).filter(
            Q(expiration_date__isnull=True) | Q(expiration_date__gt=check_date)
        ).values('staff_id').distinct()
        valid_staff_ids = [r['staff_id'] for r in valid_staff]

        # Exclure les soignants déjà sur un shift chevauchant la même date et horaire
        overlapping_staff = ShiftAssignment.objects.filter(
            shift__start_datetime__lt=shift.end_datetime,
            shift__end_datetime__gt=shift.start_datetime
        ).values_list('staff_id', flat=True)

        eligible_staff = Staff.objects.filter(
            is_active=True
        ).exclude(
            id__in=absent_staff
        ).exclude(
            id__in=overlapping_staff
        ).filter(
            id__in=valid_staff_ids
        )

        serializer = StaffSerializer(eligible_staff, many=True)
        return Response(serializer.data)


def does_generated_assignment_conflict(staff_id, shift, tentative_assignments):
    for assigned in tentative_assignments.get(staff_id, []):
        if assigned.start_datetime < shift.end_datetime and assigned.end_datetime > shift.start_datetime:
            return True
    return False


def staff_is_eligible_for_shift(staff, shift, check_date):
    # Règle 1: Activité
    if not staff.is_active:
        return False, "Soignant inactif"

    # Règle 2: Absences
    if Absence.objects.filter(
        staff=staff,
        start_date__lte=check_date,
    ).filter(
        Q(actual_end_date__isnull=False, actual_end_date__gte=check_date) |
        Q(actual_end_date__isnull=True, expected_end_date__gte=check_date)
    ).exists():
        return False, "En absence (congé/maladie)"

    # Règle 3: Chevauchement
    if ShiftAssignment.objects.filter(
        staff=staff,
        shift__start_datetime__lt=shift.end_datetime,
        shift__end_datetime__gt=shift.start_datetime
    ).exists():
        return False, "Déjà affecté sur ce créneau"

    # Règle 4: Temps de repos (12h par défaut ou via Rule)
    rest_rule = Rule.objects.filter(rule_type='repos_minimal').first()
    min_rest_hours = float(rest_rule.value) if rest_rule else 12.0
    
    # Check previous
    prev_shift = ShiftAssignment.objects.filter(
        staff=staff,
        shift__end_datetime__lte=shift.start_datetime
    ).order_by('-shift__end_datetime').first()
    if prev_shift:
        diff = (shift.start_datetime - prev_shift.shift.end_datetime).total_seconds()
        if diff < min_rest_hours * 3600:
            return False, f"Repos insuffisant ({round(diff/3600, 1)}h < {min_rest_hours}h)"
            
    # Check next (if any future assignments already exist)
    next_shift = ShiftAssignment.objects.filter(
        staff=staff,
        shift__start_datetime__gte=shift.end_datetime
    ).order_by('shift__start_datetime').first()
    if next_shift:
        diff = (next_shift.shift.start_datetime - shift.end_datetime).total_seconds()
        if diff < min_rest_hours * 3600:
            return False, f"Repos insuffisant avant garde suivante ({round(diff/3600, 1)}h < {min_rest_hours}h)"

    # Règle 5: Certifications requises
    required_ids = list(ShiftRequiredCertification.objects.filter(shift=shift).values_list('certification_id', flat=True))
    if required_ids:
        staff_certs = set(StaffCertification.objects.filter(
            staff=staff,
            certification_id__in=required_ids,
            obtained_date__lte=check_date
        ).filter(
            Q(expiration_date__isnull=True) | Q(expiration_date__gt=check_date)
        ).values_list('certification_id', flat=True))
        
        missing_ids = set(required_ids) - staff_certs
        if missing_ids:
            missing_names = list(Certification.objects.filter(id__in=missing_ids).values_list('name', flat=True))
            return False, f"Certifications manquantes: {', '.join(missing_names)}"

    # Règle 6: Contrat actif et Travail de Nuit
    contract = Contract.objects.filter(
        staff=staff,
        start_date__lte=check_date
    ).filter(
        Q(end_date__isnull=True) | Q(end_date__gte=check_date)
    ).order_by('-start_date').first()
    
    if not contract:
        return False, "Pas de contrat actif"
        
    if shift.shift_type and shift.shift_type.name.lower() == 'nuit':
        if not contract.contract_type.night_shift_allowed:
            return False, "Travail de nuit non autorisé par le contrat"

    # Règle 7: Limite heures hebdomadaires
    start_of_week = shift.start_datetime.date() - timedelta(days=shift.start_datetime.weekday())
    end_of_week = start_of_week + timedelta(days=6)
    
    weekly_hours = sum(a.shift.shift_type.duration_hours for a in ShiftAssignment.objects.filter(
        staff=staff, shift__start_datetime__date__range=[start_of_week, end_of_week]
    ) if a.shift.shift_type)
    
    current_hours = shift.shift_type.duration_hours if shift.shift_type else 0
    if weekly_hours + current_hours > contract.contract_type.max_hours_per_week:
        return False, f"Limite heures hebdo atteinte ({weekly_hours + current_hours}h > {contract.contract_type.max_hours_per_week}h)"

    # Règle 8: Contraintes impératives (Hard Preferences)
    if Preference.objects.filter(
        staff=staff,
        is_hard_constraint=True,
        start_date__lte=check_date
    ).filter(
        Q(end_date__isnull=True) | Q(end_date__gte=check_date)
    ).exists():
        return False, "Contrainte impérative (préférence bloquante)"

    return True, None


def calculate_soft_penalty(staff, shift, tentative_assignments):
    penalty = 0
    check_date = shift.start_datetime.date()
    
    # 1. Équilibrage de charge (proportionnel aux gardes déjà prévues)
    total_assigned = ShiftAssignment.objects.filter(staff=staff).count() + len(tentative_assignments.get(staff.id, []))
    penalty += total_assigned * 10
    
    # 2. Nuits consécutives
    if shift.shift_type and shift.shift_type.name.lower() == 'nuit':
        # Vérifier si a fait une nuit hier
        hier = check_date - timedelta(days=1)
        a_fait_nuit_hier = ShiftAssignment.objects.filter(
            staff=staff, shift__start_datetime__date=hier, shift__shift_type__name__iexact='nuit'
        ).exists() or any(a.start_datetime.date() == hier and a.shift_type.name.lower() == 'nuit' for a in tentative_assignments.get(staff.id, []))
        
        if a_fait_nuit_hier:
            penalty += 50 # Pénalité pour nuits consécutives
            
    # 3. Préférences "molles"
    soft_prefs = Preference.objects.filter(
        staff=staff,
        is_hard_constraint=False,
        start_date__lte=check_date
    ).filter(
        Q(end_date__isnull=True) | Q(end_date__gte=check_date)
    )
    for pref in soft_prefs:
        # Si la préférence est de type "pas de nuit" et c'est une nuit
        if 'nuit' in (pref.description or '').lower() and shift.shift_type and shift.shift_type.name.lower() == 'nuit':
            penalty += 30
        # On pourrait ajouter d'autres types de préférences ici
        
    # 4. Continuité de soins (Bonus si déjà dans l'unité hier)
    hier = check_date - timedelta(days=1)
    etait_la_hier = ShiftAssignment.objects.filter(
        staff=staff, shift__start_datetime__date=hier, shift__care_unit=shift.care_unit
    ).exists() or any(a.start_datetime.date() == hier and a.care_unit == shift.care_unit for a in tentative_assignments.get(staff.id, []))
    
    if etait_la_hier:
        penalty -= 15 # Bonus pour la continuité
        
    return penalty


class GeneratePlanningView(APIView):
    def post(self, request):
        start_date_str = request.data.get('start_date')
        end_date_str = request.data.get('end_date')
        service_id = request.data.get('service_id')

        if not start_date_str or not end_date_str or not service_id:
            return Response({'detail': 'start_date, end_date, service_id requis'}, status=status.HTTP_400_BAD_REQUEST)

        start_date = parse_date(start_date_str)
        end_date = parse_date(end_date_str)
        if not start_date or not end_date or start_date > end_date:
            return Response({'detail': 'Dates invalides'}, status=status.HTTP_400_BAD_REQUEST)

        # 1. PRE-FETCH DATA (Optimization)
        shifts = list(Shift.objects.filter(
            care_unit__service_id=service_id,
            start_datetime__date__gte=start_date,
            end_datetime__date__lte=end_date
        ).select_related('care_unit', 'shift_type').order_by('start_datetime'))

        if not shifts:
            return Response({
                'from': start_date, 'to': end_date, 'service_id': service_id,
                'assignments_count': 0,
                'unfilled_shifts': 0,
                'penalty_score': 0,
                'details': [],
                'detail': 'Aucun shift trouvé pour cette période/service'
            }, status=status.HTTP_200_OK)

        all_active_staff = list(Staff.objects.filter(is_active=True))
        staff_ids = [s.id for s in all_active_staff]

        # Bulk fetch absences
        absences = list(Absence.objects.filter(
            staff_id__in=staff_ids,
            start_date__lte=end_date,
        ).filter(Q(actual_end_date__gte=start_date) | Q(actual_end_date__isnull=True, expected_end_date__gte=start_date)))
        absences_by_staff = defaultdict(list)
        for a in absences: absences_by_staff[a.staff_id].append(a)

        # Bulk fetch contracts
        contracts = list(Contract.objects.filter(
            staff_id__in=staff_ids,
            start_date__lte=end_date
        ).select_related('contract_type').order_by('start_date'))
        contracts_by_staff = defaultdict(list)
        for c in contracts: contracts_by_staff[c.staff_id].append(c)

        # Bulk fetch certifications
        staff_certs_list = list(StaffCertification.objects.filter(
            staff_id__in=staff_ids
        ).select_related('certification'))
        certs_by_staff = defaultdict(list)
        for sc in staff_certs_list: certs_by_staff[sc.staff_id].append(sc)

        # Bulk fetch existing assignments to check rest time and weekly hours
        # We fetch 7 days before to be sure to have the start of the week for any day
        existing_assignments = list(ShiftAssignment.objects.filter(
            staff_id__in=staff_ids,
            shift__start_datetime__date__gte=start_date - timedelta(days=7),
            shift__end_datetime__date__lte=end_date + timedelta(days=7)
        ).select_related('shift', 'shift__shift_type'))
        assignments_by_staff = defaultdict(list)
        for ea in existing_assignments: assignments_by_staff[ea.staff_id].append(ea.shift)

        # Rules
        rest_rule = Rule.objects.filter(rule_type='repos_minimal').first()
        min_rest_hours = float(rest_rule.value) if rest_rule else 12.0

        generated = []
        total_penalty_score = 0
        tentative_assignments = defaultdict(list)

        # 2. CORE LOOP
        for shift in shifts:
            check_date = shift.start_datetime.date()
            eligible_candidates = []
            excluded_reasons = []

            # Required certs for this shift
            required_certs = set(ShiftRequiredCertification.objects.filter(shift=shift).values_list('certification_id', flat=True))

            for staff in all_active_staff:
                # Optimized Eligibility Check (In-Memory)
                is_eligible, reason = self._check_eligibility_optimized(
                    staff, shift, check_date, 
                    absences_by_staff[staff.id], 
                    contracts_by_staff[staff.id],
                    certs_by_staff[staff.id],
                    assignments_by_staff[staff.id],
                    tentative_assignments[staff.id],
                    required_certs,
                    min_rest_hours
                )
                
                if is_eligible:
                    eligible_candidates.append(staff)
                else:
                    excluded_reasons.append(f"{staff}: {reason}")
            
            # Scorer
            scored_candidates = []
            for staff in eligible_candidates:
                score = calculate_soft_penalty_optimized(staff, shift, assignments_by_staff[staff.id], tentative_assignments)
                scored_candidates.append((staff, score))
            
            scored_candidates.sort(key=lambda x: x[1])

            required = max(shift.min_staff or 1, 1)
            max_allowed = shift.max_staff or required
            assigned_staff_ids = []
            shift_penalty = 0

            for candidate, score in scored_candidates:
                if len(assigned_staff_ids) >= max_allowed:
                    break
                assigned_staff_ids.append(candidate.id)
                tentative_assignments[candidate.id].append(shift)
                shift_penalty += max(0, score)

            if len(assigned_staff_ids) < required:
                generated.append({
                    'shift_id': shift.id,
                    'assigned_staff': assigned_staff_ids or None,
                    'reason': 'soignants insuffisants',
                    'excluded_details': excluded_reasons[:10], # Limit output size
                    'needed': required,
                    'assigned_count': len(assigned_staff_ids)
                })
                shift_penalty += 100 * (required - len(assigned_staff_ids))
            else:
                generated.append({
                    'shift_id': shift.id,
                    'assigned_staff': assigned_staff_ids,
                    'assigned_count': len(assigned_staff_ids)
                })

            total_penalty_score += shift_penalty

        return Response({
            'from': start_date, 'to': end_date, 'service_id': service_id,
            'assignments_count': len([x for x in generated if x.get('assigned_staff')]),
            'unfilled_shifts': len([x for x in generated if not x.get('assigned_staff')]),
            'penalty_score': total_penalty_score,
            'details': generated,
        }, status=status.HTTP_200_OK)

    def _check_eligibility_optimized(self, staff, shift, check_date, staff_absences, staff_contracts, staff_certs, existing_shifts, tentative_shifts, required_certs, min_rest_hours):
        # 1. Absences
        for a in staff_absences:
            end = a.actual_end_date or a.expected_end_date
            if a.start_date <= check_date <= end:
                return False, "En absence"

        # 2. Overlap & Rest (Merge existing + tentative)
        all_assigned = existing_shifts + tentative_shifts
        for s in all_assigned:
            # Overlap
            if s.start_datetime < shift.end_datetime and s.end_datetime > shift.start_datetime:
                return False, "Chevauchement"
            # Rest time
            if s.end_datetime <= shift.start_datetime:
                diff = (shift.start_datetime - s.end_datetime).total_seconds()
                if diff < min_rest_hours * 3600:
                    return False, f"Repos insuffisant ({round(diff/3600, 1)}h)"
            elif s.start_datetime >= shift.end_datetime:
                diff = (s.start_datetime - shift.end_datetime).total_seconds()
                if diff < min_rest_hours * 3600:
                    return False, f"Repos insuffisant avant garde suiv. ({round(diff/3600, 1)}h)"

        # 3. Certifications
        if required_certs:
            valid_cert_ids = set()
            for sc in staff_certs:
                if sc.obtained_date <= check_date and (sc.expiration_date is None or sc.expiration_date > check_date):
                    valid_cert_ids.add(sc.certification_id)
            
            if not required_certs.issubset(valid_cert_ids):
                return False, "Certs manquantes"

        # 4. Contract
        active_contract = None
        for c in staff_contracts:
            if c.start_date <= check_date and (c.end_date is None or c.end_date >= check_date):
                active_contract = c
        
        if not active_contract: return False, "Pas de contrat"
        if shift.shift_type and shift.shift_type.name.lower() == 'nuit' and not active_contract.contract_type.night_shift_allowed:
            return False, "Nuit interdite"

        # 5. Hard Preferences (Impératives)
        from .models import Preference
        hard_prefs = Preference.objects.filter(
            staff=staff,
            is_hard_constraint=True,
            start_date__lte=check_date
        ).filter(
            Q(end_date__isnull=True) | Q(end_date__gte=check_date)
        )
        if hard_prefs.exists():
            return False, "Contrainte impérative"

        # 6. Weekly hours
        start_of_week = check_date - timedelta(days=check_date.weekday())
        end_of_week = start_of_week + timedelta(days=6)
        weekly_hours = sum(s.shift_type.duration_hours for s in all_assigned if s.shift_type and start_of_week <= s.start_datetime.date() <= end_of_week)
        current_hours = shift.shift_type.duration_hours if shift.shift_type else 0
        if weekly_hours + current_hours > active_contract.contract_type.max_hours_per_week:
            return False, f"Heures hebdo max ({active_contract.contract_type.max_hours_per_week}h)"

        return True, None

def calculate_soft_penalty_optimized(staff, shift, existing_shifts, tentative_assignments):
    penalty = 0
    check_date = shift.start_datetime.date()
    all_assigned = existing_shifts + tentative_assignments.get(staff.id, [])
    
    # Charge
    penalty += len(all_assigned) * 10
    
    # Nuits consécutives
    if shift.shift_type and shift.shift_type.name.lower() == 'nuit':
        hier = check_date - timedelta(days=1)
        if any(s.start_datetime.date() == hier and s.shift_type and s.shift_type.name.lower() == 'nuit' for s in all_assigned):
            penalty += 50
            
    # Continuité
    hier = check_date - timedelta(days=1)
    if any(s.start_datetime.date() == hier and s.care_unit_id == shift.care_unit_id for s in all_assigned):
        penalty -= 15
        
    return penalty



class CommitPlanningView(APIView):
    def post(self, request):
        assignments = request.data.get('assignments')
        if not isinstance(assignments, list):
            return Response({'detail': 'assignments (liste) requise'}, status=status.HTTP_400_BAD_REQUEST)

        created = []
        errors = []

        try:
            with transaction.atomic():
                for idx, item in enumerate(assignments):
                    shift_id = item.get('shift_id')
                    staff_value = item.get('assigned_staff')
                    if not shift_id or not staff_value:
                        errors.append({'index': idx, 'detail': 'shift_id et assigned_staff requis'})
                        continue

                    if isinstance(staff_value, list):
                        staff_ids = staff_value
                    else:
                        staff_ids = [staff_value]

                    try:
                        shift = Shift.objects.get(pk=shift_id)
                    except Shift.DoesNotExist:
                        errors.append({'index': idx, 'detail': 'shift_id introuvable'})
                        continue

                    for staff_id in staff_ids:
                        try:
                            staff = Staff.objects.get(pk=staff_id)
                        except Staff.DoesNotExist:
                            errors.append({'index': idx, 'detail': f'staff_id {staff_id} introuvable'})
                            continue

                        serializer = ShiftAssignmentSerializer(data={'shift': shift.id, 'staff': staff.id})
                        if not serializer.is_valid():
                            # En cas d'erreur de validation, on lève une exception pour rollback
                            raise ValueError({'index': idx, 'staff_id': staff_id, 'errors': serializer.errors})

                        serializer.save()
                        created.append(serializer.data)
        except ValueError as e:
            return Response({'created': 0, 'errors': e.args[0]}, status=status.HTTP_400_BAD_REQUEST)
        except Exception as e:
            return Response({'created': 0, 'detail': str(e)}, status=status.HTTP_500_INTERNAL_SERVER_ERROR)

        return Response({'created': len(created)}, status=status.HTTP_201_CREATED)


class GenerateAndCommitPlanningView(APIView):
    def post(self, request):
        # Réutilise la logique de génération, puis persiste en ShiftAssignment
        generate_view = GeneratePlanningView()
        generate_response = generate_view.post(request)
        if generate_response.status_code != status.HTTP_200_OK:
            return generate_response

        data = generate_response.data
        assignments = [a for a in data['details'] if a.get('assigned_staff')]

        commit_request_data = {'assignments': assignments}
        commit_view = CommitPlanningView()
        class DummyRequest:
            data = commit_request_data
        commit_response = commit_view.post(DummyRequest())

        return Response({
            'generate': data,
            'commit': commit_response.data,
            'commit_status': commit_response.status_code
        }, status=status.HTTP_200_OK if commit_response.status_code == status.HTTP_201_CREATED else status.HTTP_400_BAD_REQUEST)


class ClearPlanningView(APIView):
    def post(self, request):
        service_id = request.data.get('service_id')
        start_date = parse_date(request.data.get('start_date', ''))
        end_date = parse_date(request.data.get('end_date', ''))

        if not service_id or not start_date or not end_date or start_date > end_date:
            return Response({'detail': 'service_id, start_date, end_date sont requis et valides'}, status=status.HTTP_400_BAD_REQUEST)

        shifts = Shift.objects.filter(
            care_unit__service_id=service_id,
            start_datetime__date__gte=start_date,
            end_datetime__date__lte=end_date
        )

        deleted, _ = ShiftAssignment.objects.filter(shift__in=shifts).delete()
        return Response({'deleted': deleted}, status=status.HTTP_200_OK)


class ClearAllPlanningView(APIView):
    def post(self, request):
        deleted, _ = ShiftAssignment.objects.all().delete()
        return Response({'deleted': deleted}, status=status.HTTP_200_OK)


from django.contrib.auth.mixins import LoginRequiredMixin

class HomeView(LoginRequiredMixin, TemplateView):
    template_name = 'planning/index.html'

class ManagementView(LoginRequiredMixin, TemplateView):
    template_name = 'planning/management.html'
