from django.test import TestCase
from rest_framework.test import APIClient
from rest_framework import status
from .models import (
    Staff, Role, ShiftType, Service, CareUnit, Shift, 
    StaffCertification, ShiftAssignment, ContractType, Contract, Rule, Preference
)
from datetime import datetime, timedelta

from django.utils import timezone

class Phase3ConstraintsTests(TestCase):
    def setUp(self):
        self.client = APIClient()
        self.staff = Staff.objects.create(first_name='Hard', last_name='Worker', email='hard@test.com', is_active=True)
        self.ctype = ContractType.objects.create(name='CDI', max_hours_per_week=20, night_shift_allowed=True)
        Contract.objects.create(staff=self.staff, contract_type=self.ctype, start_date='2026-01-01')
        
        self.service = Service.objects.create(name='Test Service', bed_capacity=10)
        self.unit = CareUnit.objects.create(service=self.service, name='Unit A')
        self.stype = ShiftType.objects.create(name='Standard', duration_hours=8)
        self.nuit = ShiftType.objects.create(name='Nuit', duration_hours=12)

    def test_rest_period_constraint(self):
        # Créer deux shifts avec moins de 12h d'écart
        s1 = Shift.objects.create(
            care_unit=self.unit, shift_type=self.stype,
            start_datetime=timezone.make_aware(datetime(2026, 4, 1, 8, 0)), 
            end_datetime=timezone.make_aware(datetime(2026, 4, 1, 16, 0))
        )
        s2 = Shift.objects.create(
            care_unit=self.unit, shift_type=self.stype,
            start_datetime=timezone.make_aware(datetime(2026, 4, 1, 20, 0)), 
            end_datetime=timezone.make_aware(datetime(2026, 4, 2, 4, 0))
        )
        # 16:00 à 20:00 = 4h de repos seulement
        
        # Premier OK
        resp1 = self.client.post('/api/shift-assignments/', {'staff': self.staff.id, 'shift': s1.id}, format='json')
        self.assertEqual(resp1.status_code, status.HTTP_201_CREATED)
        
        # Deuxième devrait échouer (repos insuffisant)
        resp2 = self.client.post('/api/shift-assignments/', {'staff': self.staff.id, 'shift': s2.id}, format='json')
        self.assertEqual(resp2.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn('Repos insuffisant', str(resp2.data))

    def test_weekly_hours_limit(self):
        # Max hours is 20. Two 8h shifts = 16h (OK). Three = 24h (FAIL).
        s1 = Shift.objects.create(care_unit=self.unit, shift_type=self.stype,
            start_datetime=timezone.make_aware(datetime(2026, 4, 1, 8, 0)), 
            end_datetime=timezone.make_aware(datetime(2026, 4, 1, 16, 0)))
        s2 = Shift.objects.create(care_unit=self.unit, shift_type=self.stype,
            start_datetime=timezone.make_aware(datetime(2026, 4, 2, 8, 0)), 
            end_datetime=timezone.make_aware(datetime(2026, 4, 2, 16, 0)))
        s3 = Shift.objects.create(care_unit=self.unit, shift_type=self.stype,
            start_datetime=timezone.make_aware(datetime(2026, 4, 3, 8, 0)), 
            end_datetime=timezone.make_aware(datetime(2026, 4, 3, 16, 0)))
            
        self.client.post('/api/shift-assignments/', {'staff': self.staff.id, 'shift': s1.id}, format='json')
        self.client.post('/api/shift-assignments/', {'staff': self.staff.id, 'shift': s2.id}, format='json')
        
        resp = self.client.post('/api/shift-assignments/', {'staff': self.staff.id, 'shift': s3.id}, format='json')
        self.assertEqual(resp.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn('Limite d heures hebdomadaires dépassée', str(resp.data))

    def test_hard_preference_constraint(self):
        # Ajouter une contrainte impérative
        Preference.objects.create(staff=self.staff, start_date='2026-04-01', is_hard_constraint=True, description='Religieux')
        
        s1 = Shift.objects.create(care_unit=self.unit, shift_type=self.stype,
            start_datetime=timezone.make_aware(datetime(2026, 4, 1, 8, 0)), 
            end_datetime=timezone.make_aware(datetime(2026, 4, 1, 16, 0)))
            
        resp = self.client.post('/api/shift-assignments/', {'staff': self.staff.id, 'shift': s1.id}, format='json')
        self.assertEqual(resp.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn('contrainte impérative', str(resp.data))

    def test_soft_constraints_scoring(self):
        # Créer deux soignants, l'un a déjà une garde, l'autre non
        staff2 = Staff.objects.create(first_name='Lazy', last_name='One', email='lazy@test.com', is_active=True)
        Contract.objects.create(staff=staff2, contract_type=self.ctype, start_date='2026-01-01')
        
        s1 = Shift.objects.create(care_unit=self.unit, shift_type=self.stype,
            start_datetime=timezone.make_aware(datetime(2026, 4, 1, 8, 0)), 
            end_datetime=timezone.make_aware(datetime(2026, 4, 1, 16, 0)))
        
        # Assigner staff1 à un shift proche dans le temps pour l'alourdir sans conflit
        s_old = Shift.objects.create(care_unit=self.unit, shift_type=self.stype,
            start_datetime=timezone.make_aware(datetime(2026, 3, 31, 8, 0)), 
            end_datetime=timezone.make_aware(datetime(2026, 3, 31, 16, 0)))
        ShiftAssignment.objects.create(staff=self.staff, shift=s_old)
        
        # Générer planning : staff2 devrait être choisi car moins chargé (score de pénalité plus bas)
        resp = self.client.post('/api/planning/generate/', {
            'service_id': self.service.id,
            'start_date': '2026-04-01',
            'end_date': '2026-04-01'
        }, format='json')
        
        self.assertEqual(resp.status_code, status.HTTP_200_OK)
        assigned = resp.data['details'][0]['assigned_staff']
        self.assertEqual(assigned[0], staff2.id)
