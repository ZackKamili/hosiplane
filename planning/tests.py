from django.test import TestCase
from rest_framework.test import APIClient
from rest_framework import status
from .models import (
    Staff, Role, Specialty, Certification, ShiftType, Service, CareUnit,
    Shift, ShiftRequiredCertification, StaffCertification, ShiftAssignment, Absence,
    AbsenceType, ContractType, Contract
)
from datetime import datetime, timedelta


class ApiStaffTests(TestCase):
    def setUp(self):
        self.client = APIClient()
        self.role = Role.objects.create(name='IDE')
        self.staff1 = Staff.objects.create(
            first_name='Test', last_name='User1', email='u1@test.com', phone='010', is_active=True
        )
        self.staff2 = Staff.objects.create(
            first_name='Test', last_name='User2', email='u2@test.com', phone='011', is_active=True
        )
        self.cert = Certification.objects.create(name='Cert A')
        self.contract_type = ContractType.objects.create(name='CDI', max_hours_per_week=40, leave_days_per_year=30, night_shift_allowed=True)
        self.contract = Contract.objects.create(staff=self.staff1, contract_type=self.contract_type, start_date='2025-01-01', end_date=None, workload_percent=100)
        self.shift_type = ShiftType.objects.create(name='Nuit', duration_hours=12)
        self.service = Service.objects.create(name='Urgences', bed_capacity=10, criticality_level=2)
        self.care_unit = CareUnit.objects.create(service=self.service, name='Urgence 1')
        self.absence_type = AbsenceType.objects.create(name='Congé', impacts_quota=True)

        self.shift = Shift.objects.create(
            care_unit=self.care_unit,
            shift_type=self.shift_type,
            start_datetime=datetime(2026, 4, 1, 20, 0),
            end_datetime=datetime(2026, 4, 2, 8, 0),
            min_staff=1,
            max_staff=2
        )
        ShiftRequiredCertification.objects.create(shift=self.shift, certification=self.cert)

        StaffCertification.objects.create(
            staff=self.staff1,
            certification=self.cert,
            obtained_date=datetime(2025, 1, 1).date(),
            expiration_date=None
        )

    def test_staff_list(self):
        resp = self.client.get('/api/staff/')
        self.assertEqual(resp.status_code, status.HTTP_200_OK)
        self.assertGreaterEqual(len(resp.data), 2)

    def test_available_staff_for_shift(self):
        resp = self.client.get('/api/available-staff/', {
            'shift_id': self.shift.id,
            'check_date': '2026-04-01'
        })
        self.assertEqual(resp.status_code, status.HTTP_200_OK)
        # staff1 is certified, staff2 is not
        self.assertEqual(len(resp.data), 1)
        self.assertEqual(resp.data[0]['id'], self.staff1.id)

    def test_excluded_by_absence(self):
        Absence.objects.create(
            staff=self.staff1,
            absence_type=self.absence_type,
            start_date='2026-04-01',
            expected_end_date='2026-04-03',
            actual_end_date=None,
            is_planned=True
        )
        resp = self.client.get('/api/available-staff/', {
            'shift_id': self.shift.id,
            'check_date': '2026-04-01'
        })
        self.assertEqual(resp.status_code, status.HTTP_200_OK)
        self.assertEqual(len(resp.data), 0)

    def test_shift_assignment_overlap(self):
        # Création d'une première affectation valide
        resp1 = self.client.post('/api/shift-assignments/', {
            'shift': self.shift.id,
            'staff': self.staff1.id
        }, format='json')
        self.assertEqual(resp1.status_code, status.HTTP_201_CREATED)

        # Création d'un shift chevauchant
        shift2 = Shift.objects.create(
            care_unit=self.care_unit,
            shift_type=self.shift_type,
            start_datetime=datetime(2026, 4, 1, 22, 0),
            end_datetime=datetime(2026, 4, 2, 10, 0),
            min_staff=1,
            max_staff=2
        )

        ShiftRequiredCertification.objects.create(shift=shift2, certification=self.cert)

        resp2 = self.client.post('/api/shift-assignments/', {
            'shift': shift2.id,
            'staff': self.staff1.id
        }, format='json')
        self.assertEqual(resp2.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn('Le soignant a déjà une garde qui se chevauche.', str(resp2.data))

    def test_generate_commit_clear_planning(self):
        # Génération automatique
        resp = self.client.post('/api/planning/generate/', {
            'service_id': self.service.id,
            'start_date': '2026-04-01',
            'end_date': '2026-04-03'
        }, format='json')
        self.assertEqual(resp.status_code, status.HTTP_200_OK)
        self.assertEqual(resp.data['unfilled_shifts'], 0)
        self.assertEqual(resp.data['penalty_score'], 0)

        assignments = resp.data['details']
        self.assertTrue(len(assignments) >= 1)

        # Commit en base
        resp_commit = self.client.post('/api/planning/commit/', {'assignments': assignments}, format='json')
        self.assertEqual(resp_commit.status_code, status.HTTP_201_CREATED)

        # calc expected (1 ou plus par shift)
        expected_assigned = sum(len(item.get('assigned_staff') if isinstance(item.get('assigned_staff'), list) else [item.get('assigned_staff')]) for item in assignments if item.get('assigned_staff'))
        self.assertEqual(resp_commit.data['created'], expected_assigned)

        count = ShiftAssignment.objects.filter(shift__care_unit__service=self.service).count()
        self.assertEqual(count, expected_assigned)

        # Effacement/re-génération (clear)
        resp_clear = self.client.post('/api/planning/clear/', {
            'service_id': self.service.id,
            'start_date': '2026-04-01',
            'end_date': '2026-04-03'
        }, format='json')
        self.assertEqual(resp_clear.status_code, status.HTTP_200_OK)
        self.assertGreaterEqual(resp_clear.data['deleted'], 1)

        count2 = ShiftAssignment.objects.filter(shift__care_unit__service=self.service).count()
        self.assertEqual(count2, 0)

    def test_generate_and_commit(self):
        resp = self.client.post('/api/planning/generate-commit/', {
            'service_id': self.service.id,
            'start_date': '2026-04-01',
            'end_date': '2026-04-03'
        }, format='json')
        self.assertEqual(resp.status_code, status.HTTP_200_OK)
        self.assertIn('generate', resp.data)
        self.assertIn('commit', resp.data)
        self.assertEqual(resp.data['generate']['unfilled_shifts'], 0)
        self.assertEqual(resp.data['generate']['penalty_score'], 0)
        self.assertEqual(resp.data['commit']['created'], len(resp.data['generate']['details']))

        count = ShiftAssignment.objects.filter(shift__care_unit__service=self.service).count()
        self.assertEqual(count, len(resp.data['generate']['details']))

    def test_generate_planning_with_multiple_required_staff(self):
        # Création d'un deuxième soignant certifié
        staff3 = Staff.objects.create(
            first_name='Test', last_name='User3', email='u3@test.com', phone='012', is_active=True
        )
        Contract.objects.create(staff=staff3, contract_type=self.contract_type, start_date='2025-01-01', end_date=None, workload_percent=100)
        StaffCertification.objects.create(
            staff=staff3,
            certification=self.cert,
            obtained_date=datetime(2025, 1, 1).date(),
            expiration_date=None
        )

        # Shift nécessitant deux soignants
        shift2 = Shift.objects.create(
            care_unit=self.care_unit,
            shift_type=self.shift_type,
            start_datetime=datetime(2026, 4, 2, 20, 0),
            end_datetime=datetime(2026, 4, 3, 8, 0),
            min_staff=2,
            max_staff=2
        )
        ShiftRequiredCertification.objects.create(shift=shift2, certification=self.cert)

        resp = self.client.post('/api/planning/generate/', {
            'service_id': self.service.id,
            'start_date': '2026-04-01',
            'end_date': '2026-04-03'
        }, format='json')
        self.assertEqual(resp.status_code, status.HTTP_200_OK)

        # le shift2 doit avoir 2 staff affectés
        shift2_info = next((item for item in resp.data['details'] if item['shift_id'] == shift2.id), None)
        self.assertIsNotNone(shift2_info)
        self.assertEqual(len(shift2_info['assigned_staff']), 2)

    def test_generate_planning_avoids_double_assignment_on_overlapping_shifts(self):
        staff3 = Staff.objects.create(
            first_name='Test', last_name='User3', email='u3@test.com', phone='012', is_active=True
        )
        Contract.objects.create(staff=staff3, contract_type=self.contract_type, start_date='2025-01-01', end_date=None, workload_percent=100)
        StaffCertification.objects.create(
            staff=staff3,
            certification=self.cert,
            obtained_date=datetime(2025, 1, 1).date(),
            expiration_date=None
        )

        service2 = Service.objects.create(name='Urgences2', bed_capacity=10, criticality_level=2)
        care_unit2 = CareUnit.objects.create(service=service2, name='Urgence 2')

        shift_a = Shift.objects.create(
            care_unit=care_unit2,
            shift_type=self.shift_type,
            start_datetime=datetime(2026, 4, 1, 20, 0),
            end_datetime=datetime(2026, 4, 2, 8, 0),
            min_staff=1,
            max_staff=1
        )
        ShiftRequiredCertification.objects.create(shift=shift_a, certification=self.cert)

        shift_b = Shift.objects.create(
            care_unit=care_unit2,
            shift_type=self.shift_type,
            start_datetime=datetime(2026, 4, 1, 22, 0),
            end_datetime=datetime(2026, 4, 2, 10, 0),
            min_staff=1,
            max_staff=1
        )
        ShiftRequiredCertification.objects.create(shift=shift_b, certification=self.cert)

        resp = self.client.post('/api/planning/generate/', {
            'service_id': service2.id,
            'start_date': '2026-04-01',
            'end_date': '2026-04-02'
        }, format='json')

        self.assertEqual(resp.status_code, status.HTTP_200_OK)

        shift_a_info = next((item for item in resp.data['details'] if item['shift_id'] == shift_a.id), None)
        shift_b_info = next((item for item in resp.data['details'] if item['shift_id'] == shift_b.id), None)

        self.assertIsNotNone(shift_a_info)
        self.assertIsNotNone(shift_b_info)
        self.assertEqual(len(shift_a_info['assigned_staff']), 1)
        self.assertEqual(len(shift_b_info['assigned_staff']), 1)
        self.assertNotEqual(shift_a_info['assigned_staff'][0], shift_b_info['assigned_staff'][0])



