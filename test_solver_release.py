"""Acceptance tests for the supported FloodOpt hydraulic-core release."""
import importlib.util
import math
import unittest
import numpy as np
import torch
import differentiable_hydraulics as engine

class SolverReleaseChecks(unittest.TestCase):
    def setUp(self):
        self.assertTrue(hasattr(engine,"Boundary"),"Boundary-aware solver release is not implemented")
        self.B=engine.Boundary
        self.z=torch.zeros((3,4),dtype=torch.float64)

    def test_discharge_inflow_and_outflow_signs_on_all_edges(self):
        for side,length in [("left",3),("right",3),("bottom",4),("top",4)]:
            with self.subTest(side=side):
                r=engine.simulate(self.z,cell_size=5.,duration=.5,dt=.05,
                                  boundaries={side:self.B("discharge",-.01)})
                self.assertAlmostEqual(r.budget[-1]["net_boundary_m3"],.01*length*5*.5,places=11)
                self.assertAlmostEqual(float(r.depth.sum())*25,.01*length*5*.5,places=11)

    def test_prescribed_outflow_cannot_remove_unavailable_water(self):
        r=engine.simulate([[0.]],initial=[[.01]],cell_size=5.,duration=1.,dt=.1,
                          boundaries={"right":self.B("discharge",10.)})
        self.assertEqual(r.depth.item(),0.)
        self.assertAlmostEqual(r.budget[-1]["net_boundary_m3"],-.25,places=12)

    def test_stage_boundary_vector_and_gradient(self):
        stage=torch.tensor([.22,.24,.21],dtype=torch.float64,requires_grad=True)
        def f(v):
            return engine.simulate(self.z,initial=.1,cell_size=5.,duration=.3,dt=.05,
                boundaries={"left":self.B("stage",v)}).loss
        g,=torch.autograd.grad(f(stage),stage)
        self.assertTrue(torch.isfinite(g).all())
        eps=1e-6;d=torch.tensor([1.,-.3,.5],dtype=torch.float64)
        fd=(f(stage.detach()+eps*d)-f(stage.detach()-eps*d))/(2*eps)
        torch.testing.assert_close((g*d).sum(),fd,atol=1e-9,rtol=1e-5)

    def test_open_boundary_is_outflow_only(self):
        qx=torch.full((3,5),.01,dtype=torch.float64)
        r=engine.simulate(self.z,initial=.2,cell_size=5.,duration=.2,dt=.02,
            initial_flow=(qx,torch.zeros((4,4),dtype=torch.float64)),
            boundaries={"left":self.B("open"),"right":self.B("open")})
        self.assertTrue(all(v["net_boundary_m3"]<=1e-14 for v in r.budget))
        self.assertGreaterEqual(r.flow_x[:,0].min().item(),0.)
        self.assertGreaterEqual(r.flow_x[:,-1].min().item(),0.)

    def test_all_edge_stage_rest_on_linear_terrain(self):
        y,x=torch.meshgrid(torch.arange(3,dtype=torch.float64),torch.arange(4,dtype=torch.float64),indexing="ij")
        z=.02*x+.01*y
        bc={s:self.B("stage",.5) for s in ("left","right","bottom","top")}
        r=engine.simulate(z,initial=.5-z,duration=1.,dt=.05,boundaries=bc,friction_mode="vector")
        torch.testing.assert_close(r.depth,.5-z,atol=1e-14,rtol=0)

    def test_vector_friction_preserves_exact_diagonal_uniform_flow(self):
        dx=5.;h=.2;n=.03;q=.01
        slope=n*n*q*math.sqrt(2*q*q)/h**(10/3)
        y,x=torch.meshgrid(torch.arange(4,dtype=torch.float64)+.5,torch.arange(5,dtype=torch.float64)+.5,indexing="ij")
        z=-slope*dx*(x+y)
        bc={s:self.B("discharge",v) for s,v in [("left",-q),("right",q),("bottom",-q),("top",q)]}
        r=engine.simulate(z,initial=h,cell_size=dx,duration=1.,dt=.05,n=n,boundaries=bc,
            friction_mode="vector",initial_flow=(torch.full((4,6),q,dtype=torch.float64),
                                                 torch.full((5,5),q,dtype=torch.float64)))
        torch.testing.assert_close(r.depth,torch.full_like(z,h),atol=1e-12,rtol=0)
        torch.testing.assert_close(r.flow_x,torch.full_like(r.flow_x,q),atol=1e-12,rtol=0)
        torch.testing.assert_close(r.flow_y,torch.full_like(r.flow_y,q),atol=1e-12,rtol=0)

    def test_mask_blocks_exchange_and_rain_is_counted_only_on_active_cells(self):
        mask=torch.tensor([[True,False,True],[True,False,True]])
        c=torch.full((2,3),.0002,dtype=torch.float64,requires_grad=True)
        r=engine.simulate(torch.zeros_like(c),initial=torch.zeros_like(c),duration=1.,dt=.05,
            active=mask,source=.001,capacity=c,cell_size=5.,friction_mode="vector")
        self.assertEqual(r.depth[~mask].abs().max().item(),0.)
        self.assertEqual(r.flow_x[:,1:3].abs().max().item(),0.)
        self.assertAlmostEqual(r.budget[-1]["rainfall_m3"],.1,places=12)
        self.assertLess(abs(r.budget[-1]["residual_m3"]),1e-12)
        g,=torch.autograd.grad(r.loss,c)
        self.assertEqual(g[~mask].abs().max().item(),0.)

    def test_closed_initial_boundary_flow_cannot_drive_the_interior(self):
        qx=torch.tensor([[10.,0.,0.]],dtype=torch.float64)
        r=engine.simulate([[0.,0.]],initial=.2,duration=.1,dt=.1,n=0.,
            scheme="centered",theta=.7,initial_flow=(qx,torch.zeros((2,2),dtype=torch.float64)))
        torch.testing.assert_close(r.depth,torch.full_like(r.depth,.2),atol=1e-14,rtol=0)
        self.assertEqual(r.flow_x.abs().max().item(),0.)

    def test_inactive_stage_cells_do_not_restrict_cfl(self):
        r=engine.simulate([[0.,0.,0.]],initial=[[0.,.1,0.]],active=[[False,True,False]],
            cell_size=1.,duration=.1,dt=.1,boundaries={"left":self.B("stage",1e6)})
        torch.testing.assert_close(r.depth,torch.tensor([[0.,.1,0.]],dtype=torch.float64),atol=0,rtol=0)

    def test_vector_zero_friction_preserves_negligible_water_trace(self):
        r=engine.simulate([[0.,0.]],initial=1e-200,n=0.,duration=.1,dt=.1,friction_mode="vector")
        self.assertTrue(torch.isfinite(r.depth).all())
        self.assertEqual(r.depth.min().item(),1e-200)

    def test_wet_initial_in_inactive_cell_is_rejected(self):
        with self.assertRaises(ValueError):
            engine.simulate([[0.,0.]],initial=.1,active=[[True,False]])

    def test_spatial_roughness_matches_scalar_when_uniform(self):
        h=torch.tensor([[.3,.2,.1,.15],[.16,.12,.14,.1],[.17,.2,.14,.12]],dtype=torch.float64)
        a=engine.simulate(self.z,initial=h,n=.03,duration=.5,dt=.05,friction_mode="vector")
        b=engine.simulate(self.z,initial=h,n=torch.full_like(h,.03),duration=.5,dt=.05,friction_mode="vector")
        torch.testing.assert_close(a.depth,b.depth,atol=1e-14,rtol=0)

    def test_roughness_field_and_capacity_gradients_are_finite(self):
        h=torch.tensor([[.3,.2,.1,.15],[.16,.12,.14,.1],[.17,.2,.14,.12]],dtype=torch.float64)
        n=torch.full_like(h,.03,requires_grad=True);c=torch.full_like(h,.001,requires_grad=True)
        r=engine.simulate(self.z,initial=h,n=n,capacity=c,duration=.5,dt=.05,friction_mode="vector")
        gradients=torch.autograd.grad(r.loss,(n,c))
        for g in gradients:
            self.assertTrue(torch.isfinite(g).all())
        direction=torch.linspace(-.5,.7,12,dtype=torch.float64).reshape(3,4)
        def objective(roughness):
            return engine.simulate(self.z,initial=h,n=roughness,capacity=c.detach(),
                duration=.5,dt=.05,friction_mode="vector").loss
        fd=(objective(n.detach()+1e-6*direction)-objective(n.detach()-1e-6*direction))/2e-6
        torch.testing.assert_close((gradients[0]*direction).sum(),fd,atol=1e-9,rtol=1e-5)

    def test_adaptive_forward_replays_identically(self):
        bc={"left":self.B("stage",lambda t:.2+.03*t),"right":self.B("open")}
        with torch.no_grad():
            a=engine.simulate(self.z,initial=.1,duration=2.,dt=5.,adaptive=True,boundaries=bc,source=.001)
            b=engine.simulate(self.z,initial=.1,duration=2.,dt=.1,
                timestep_schedule=a.schedule,boundaries=bc,source=.001)
        torch.testing.assert_close(a.depth,b.depth,atol=1e-13,rtol=0)
        self.assertTrue(all(v["max_cfl"]<=.7+1e-12 for v in a.budget))
        self.assertEqual(a.times[-1],2.)

    def test_adaptive_controller_cannot_silently_discard_parameter_gradients(self):
        c=torch.full_like(self.z,.001,requires_grad=True)
        with self.assertRaises(ValueError):
            engine.simulate(self.z,initial=.1,duration=1.,dt=1.,adaptive=True,capacity=c)

    def test_frozen_adaptive_schedule_capacity_gradient(self):
        h=torch.tensor([[.3,.2,.1,.15],[.16,.12,.14,.1],[.17,.2,.14,.12]],dtype=torch.float64)
        with torch.no_grad():
            pilot=engine.simulate(self.z,initial=h,duration=1.,dt=2.,adaptive=True,capacity=.001)
        c=torch.full_like(h,.001,requires_grad=True)
        f=lambda value:engine.simulate(self.z,initial=h,duration=1.,capacity=value,timestep_schedule=pilot.schedule).loss
        g,=torch.autograd.grad(f(c),c)
        d=torch.arange(12,dtype=torch.float64).reshape(3,4)/12-.3
        fd=(f(c.detach()+1e-6*d)-f(c.detach()-1e-6*d))/2e-6
        torch.testing.assert_close((g*d).sum(),fd,atol=1e-8,rtol=1e-5)

    def test_schedule_must_cover_event_with_positive_finite_steps(self):
        for steps in [(0.,1.),(-.1,1.1),(.2,.2),(float("nan"),),()]:
            with self.subTest(steps=steps),self.assertRaises(ValueError):
                engine.simulate(self.z,duration=1.,timestep_schedule=steps)

    def test_boundary_shapes_types_and_nonfinite_values_are_rejected(self):
        for bc in [{"unknown":self.B("closed")},{"left":self.B("invalid")},
                   {"left":self.B("stage",[.1,.2])},{"top":self.B("discharge",float("inf"))}]:
            with self.subTest(boundary=str(bc)),self.assertRaises(ValueError):
                engine.simulate(self.z,initial=.1,duration=.1,boundaries=bc)

    def test_unsafe_growth_adapts_without_losing_inflow(self):
        with torch.no_grad():
            r=engine.simulate([[0.]],cell_size=1.,duration=2.,dt=2.,adaptive=True,
                boundaries={"left":self.B("discharge",-1.)})
        self.assertAlmostEqual(r.depth.item(),2.,places=12)
        self.assertAlmostEqual(r.budget[-1]["net_boundary_m3"],2.,places=12)
        self.assertTrue(all(v["max_cfl"]<=.7+1e-12 for v in r.budget))

    def test_output_times_are_honored_and_history_can_be_reduced(self):
        with torch.no_grad():
            r=engine.simulate(self.z,source=.001,duration=.37,dt=1.,adaptive=True,
                             output_times=(.1,.2),store_history=False)
        self.assertTrue(any(abs(b["time_s"]-.1)<1e-14 for b in r.budget))
        self.assertTrue(any(abs(b["time_s"]-.2)<1e-14 for b in r.budget))
        self.assertEqual(len(r.history),2)

    def test_extreme_step_ratio_is_cleanly_rejected(self):
        with self.assertRaises(ValueError):
            engine.simulate(self.z,duration=1e300,dt=1e-300)

class SolverEntryChecks(unittest.TestCase):
    def setUp(self):
        self.assertIsNotNone(importlib.util.find_spec("hydraulic_solver"),"Solver entry point is missing")
        from hydraulic_solver import run_case
        self.run_case=run_case

    def test_piecewise_rain_integrates_at_declared_knots(self):
        r=self.run_case(dict(bed=[[0.]],cell_size=5.,duration=2.,dt=2.,
            source={"times":[0.,1.,2.],"values":[0.,.002,0.]}))
        self.assertAlmostEqual(r.depth.item(),.002,places=12)
        self.assertAlmostEqual(r.budget[-1]["rainfall_m3"],.05,places=12)

    def test_replay_cannot_skip_a_forcing_knot(self):
        config=dict(bed=[[0.]],cell_size=10.,duration=1.,dt=1.,
            source={"times":[0.,.5,1.],"values":[0.,1.,0.]})
        with self.assertRaises(ValueError):
            self.run_case(dict(config,timestep_schedule=[1.]))
        aligned=self.run_case(dict(config,timestep_schedule=[.5,.5]))
        self.assertAlmostEqual(aligned.depth.item(),.5,places=12)

    def test_unknown_configuration_option_is_not_silently_ignored(self):
        with self.assertRaises(ValueError):
            self.run_case(dict(bed=[[0.]],duration=1.,drainage_capcity=.1))

    def test_dry_summary_has_no_divide_by_zero_warning(self):
        import warnings
        from hydraulic_solver import summarize
        r=self.run_case(dict(bed=[[0.]],duration=.1))
        with warnings.catch_warnings():
            warnings.simplefilter("error",RuntimeWarning)
            summary=summarize(r)
        self.assertEqual(summary["final_max_froude_wet_cells"],0.)

    def test_unsorted_forcing_times_are_rejected(self):
        with self.assertRaises(ValueError):
            self.run_case(dict(bed=[[0.]],duration=1.,
                source={"times":[0.,1.,.5],"values":[0.,.001,0.]}))

class FullSWEReferenceChecks(unittest.TestCase):
    def setUp(self):
        self.assertIsNotNone(importlib.util.find_spec("reference_swe"),"Independent full-SWE reference is missing")
        from reference_swe import simulate
        self.reference=simulate

    def test_reference_rest_and_closed_volume(self):
        r=self.reference(np.ones((8,10))*.3,2.,1.)
        np.testing.assert_allclose(r.depth,.3,atol=1e-14,rtol=0)
        self.assertLess(r.max_mass_residual_m3,1e-10)

    def test_reference_ritter_dry_bed_profile(self):
        dx=.5;x=(np.arange(400)+.5)*dx-100
        initial=np.broadcast_to(np.where(x<0,1.,0.),(3,400)).copy()
        r=self.reference(initial,dx,5.)
        c=math.sqrt(9.81);xi=x/5.
        exact=np.where(xi<-c,1.,np.where(xi>2*c,0.,(2*c-xi)**2/(9*9.81)))
        wet=(exact>.001)|(r.depth[1]>.001)
        self.assertLess(np.sqrt(np.mean((r.depth[1,wet]-exact[wet])**2)),.10)
        self.assertGreaterEqual(r.depth.min(),0.)
        self.assertLess(r.max_mass_residual_m3,1e-8)

if __name__=="__main__":unittest.main()
