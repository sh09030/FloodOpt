"""Verification of physical budgets and derivatives, not just autograd availability."""
import importlib.util
import math
import unittest
import torch
from hydraulic_2d import simulate as legacy

class DifferentiableChecks(unittest.TestCase):
    def setUp(self):
        self.assertIsNotNone(importlib.util.find_spec("differentiable_hydraulics"),
                             "The differentiable hydraulic implementation is not present")
        from differentiable_hydraulics import simulate
        self.run_model = simulate

    def run_cell(self, capacity, initial=.2, source=0., duration=1., dt=.1):
        return self.run_model(torch.zeros((1,1),dtype=torch.float64),
            initial=torch.full((1,1),initial,dtype=torch.float64),
            cell_size=5.,duration=duration,dt=dt,capacity=capacity,source=source)

    def test_capacity_limited_removal_has_correct_volume_units(self):
        r=self.run_cell(.03)
        self.assertAlmostEqual(r.depth.item(),.17,places=13)
        self.assertAlmostEqual(r.budget[-1]["drained_m3"],.75,places=12)
        self.assertLess(max(abs(v["residual_m3"]) for v in r.budget),1e-12)

    def test_water_limited_removal_preserves_nonnegative_depth(self):
        c=torch.tensor([[1.]],dtype=torch.float64,requires_grad=True)
        r=self.run_cell(c,initial=.02,duration=.1)
        self.assertEqual(r.depth.item(),0.)
        self.assertAlmostEqual(r.budget[-1]["drained_m3"],.5,places=12)
        g,=torch.autograd.grad(r.loss,c)
        torch.testing.assert_close(g,torch.zeros_like(c),atol=0,rtol=0)

    def test_rainfall_is_available_to_drain_and_is_audited(self):
        r=self.run_cell(.003,initial=0.,source=.001,duration=2.)
        self.assertAlmostEqual(r.budget[-1]["rainfall_m3"],.05,places=12)
        self.assertAlmostEqual(r.budget[-1]["drained_m3"],.05,places=12)
        self.assertEqual(r.depth.item(),0.)

    def test_analytic_one_cell_complete_event_gradient(self):
        c=torch.tensor([[.03]],dtype=torch.float64,requires_grad=True)
        r=self.run_cell(c)
        g,=torch.autograd.grad(r.loss,c)
        times=torch.arange(1,11,dtype=torch.float64)*.1
        expected=(-2*times*(.2-.03*times)).mean()
        torch.testing.assert_close(g.squeeze(),expected,atol=1e-12,rtol=0)

    def test_dry_faces_have_finite_capacity_gradients(self):
        c=torch.full((3,4),.01,dtype=torch.float64,requires_grad=True)
        r=self.run_model(torch.zeros_like(c),initial=torch.zeros_like(c),
            cell_size=5.,duration=.5,dt=.1,capacity=c)
        g,=torch.autograd.grad(r.loss,c)
        self.assertTrue(torch.isfinite(g).all())
        self.assertEqual(g.abs().max().item(),0.)

    def test_smooth_multicell_loss_passes_gradcheck(self):
        h=torch.tensor([[.25,.19,.16],[.17,.22,.13]],dtype=torch.float64)
        c=torch.tensor([[.001,.002,.003],[.002,.001,.002]],dtype=torch.float64,requires_grad=True)
        f=lambda v:self.run_model(torch.zeros_like(h),initial=h,
            cell_size=5.,duration=.4,dt=.05,capacity=v).loss
        self.assertTrue(torch.autograd.gradcheck(f,(c,),eps=1e-7,atol=1e-8,rtol=1e-5))

    def test_roughness_gradient_agrees_with_directional_difference(self):
        h=torch.tensor([[.4,.2,.1],[.16,.25,.14]],dtype=torch.float64)
        n=torch.tensor(.03,dtype=torch.float64,requires_grad=True)
        f=lambda v:self.run_model(torch.zeros_like(h),initial=h,
            cell_size=2.,duration=1.,dt=.02,n=v).loss
        g,=torch.autograd.grad(f(n),n)
        difference=(f(n.detach()+1e-6)-f(n.detach()-1e-6))/2e-6
        torch.testing.assert_close(g,difference,atol=1e-9,rtol=1e-5)

    def test_forward_matches_existing_solver_without_drainage(self):
        h=torch.tensor([[.25,.19,.16],[.17,.22,.13]],dtype=torch.float64)
        for scheme,theta in [("bates",1.),("centered",.9),("upwind",.9)]:
            with self.subTest(scheme=scheme):
                a=self.run_model(torch.zeros_like(h),initial=h,cell_size=5.,
                    duration=.5,dt=.05,scheme=scheme,theta=theta,source=.001)
                b=legacy(torch.zeros_like(h),5.,.03,.5,initial=h,max_dt=.05,
                    scheme=scheme,theta=theta,source=lambda t:torch.full_like(h,.001))
                torch.testing.assert_close(a.depth,b.depth,atol=1e-13,rtol=0)

    def test_truncation_keeps_forward_state_but_changes_sensitivity(self):
        c=torch.tensor([[.03]],dtype=torch.float64,requires_grad=True)
        full=self.run_cell(c)
        truncated=self.run_model(torch.zeros_like(c),initial=torch.full_like(c,.2),
            cell_size=5.,duration=1.,dt=.1,capacity=c,truncate_every=2)
        torch.testing.assert_close(full.depth,truncated.depth,atol=0,rtol=0)
        torch.testing.assert_close(full.loss,truncated.loss,atol=1e-15,rtol=0)
        a,=torch.autograd.grad(full.loss,c)
        b,=torch.autograd.grad(truncated.loss,c)
        self.assertGreater((a-b).abs().item(),.05)

    def test_lake_at_rest_over_nonuniform_terrain(self):
        z=torch.tensor([[0.,.03,.1],[.04,.15,.02]],dtype=torch.float64)
        r=self.run_model(z,initial=.4-z,cell_size=5.,duration=2.,dt=.1)
        torch.testing.assert_close(r.depth,.4-z,atol=1e-14,rtol=0)
        self.assertEqual(r.flow_x.abs().max().item(),0.)
        self.assertEqual(r.flow_y.abs().max().item(),0.)

    def test_nonuniform_rain_drain_closed_domain_ledger(self):
        h=torch.tensor([[.02,0.,.01],[.04,.01,0.]],dtype=torch.float64)
        r=self.run_model(torch.zeros_like(h),initial=h,cell_size=3.,
            duration=2.,dt=.02,capacity=.004,source=.001)
        self.assertGreaterEqual(r.history.min().item(),0.)
        self.assertLess(max(abs(v["residual_m3"]) for v in r.budget),1e-11)

    def test_saturation_tie_has_different_one_sided_slopes(self):
        f=lambda c:self.run_cell(c,initial=.02,duration=.1).depth.item()
        eps=1e-6
        left=(f(.2)-f(.2-eps))/eps
        right=(f(.2+eps)-f(.2))/eps
        self.assertAlmostEqual(left,-.1,places=8)
        self.assertAlmostEqual(right,0.,places=8)

    def test_invalid_controls_and_fields_are_rejected(self):
        for c in [-1.,float("nan"),torch.zeros((2,2),dtype=torch.float64)]:
            with self.subTest(capacity=str(c)),self.assertRaises(ValueError):
                self.run_cell(c)
        for dt in [0.,-1.,float("inf"),float("nan")]:
            with self.subTest(dt=dt),self.assertRaises(ValueError):
                self.run_cell(0.,dt=dt)
        with self.assertRaises(ValueError):
            self.run_cell(0.,source=-.01)
        with self.assertRaises(ValueError):
            self.run_cell(0.,dt=10.,duration=10.)

    def test_noninteger_event_duration_reaches_exact_endpoint(self):
        r=self.run_cell(.03,duration=.37,dt=.1)
        self.assertEqual(r.times[-1],.37)
        self.assertAlmostEqual(r.depth.item(),.2-.03*.37,places=13)

    def test_exact_multiple_roundoff_does_not_add_zero_length_step(self):
        # .07/.01 rounds slightly above seven; ceil must not create step 8.
        c=torch.tensor(.01,dtype=torch.float64,requires_grad=True)
        wet=self.run_cell(c,duration=.07,dt=.01)
        self.assertEqual(len(wet.budget),7)
        self.assertTrue(all(row["dt_s"]>0 for row in wet.budget))
        self.assertAlmostEqual(wet.depth.item(),.1993,places=13)
        g,=torch.autograd.grad(wet.loss,c)
        self.assertTrue(torch.isfinite(g))
        dry=self.run_cell(c,initial=0.,duration=.07,dt=.01)
        self.assertEqual(dry.depth.item(),0.)

    def test_2d_wave_moves_in_both_directions(self):
        x=(torch.arange(12,dtype=torch.float64)+.5)/12
        h=1.+1e-4*torch.cos(math.pi*x[:,None])*torch.cos(math.pi*x[None,:])
        r=self.run_model(torch.zeros_like(h),initial=h,cell_size=5.,
            duration=1.,dt=.05,n=0.)
        self.assertGreater(r.flow_x.abs().max().item(),1e-7)
        self.assertGreater(r.flow_y.abs().max().item(),1e-7)
        self.assertLess(abs(r.budget[-1]["residual_m3"]),1e-9)

if __name__=="__main__":unittest.main()
