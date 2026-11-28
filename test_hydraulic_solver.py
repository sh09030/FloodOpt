import unittest
import torch
from hydraulic_1d import flux, simulate, donor_limit
from one_dimensional_solver import check_two_cell_histories
class HydraulicChecks(unittest.TestCase):
    def test_historic_regression(self):
        self.assertEqual(len(check_two_cell_histories()),6)
    def test_rest_over_terrain(self):
        z=torch.tensor([0.,.1,.2,.05,0.],dtype=torch.float64)
        h=.5-z
        r=simulate(z,5,.03,100,initial=h)
        torch.testing.assert_close(r.depth,h,atol=1e-14,rtol=0)
        self.assertEqual(r.flow.abs().max(),0)
    def test_theta_one_is_bates(self):
        a=torch.tensor([.3,.2,.1],dtype=torch.float64)
        q=torch.tensor([.01,-.02,0.],dtype=torch.float64)
        b=flux(a,a.flip(0),a*0,a*0,q,5,.1,.03)
        for scheme in ("centered","upwind"):
            torch.testing.assert_close(flux(a,a.flip(0),a*0,a*0,q,5,.1,.03,scheme,1),b,atol=0,rtol=0)
    def test_dry_wet_reversal_and_budget(self):
        r=simulate(torch.zeros(20),5,.03,100,left_stage=lambda t:.3 if t<50 else 0.,output_times=(50,))
        self.assertGreater(r.depth.sum(),0)
        self.assertGreaterEqual(r.depth.min(),0)
        self.assertLess(max(abs(v["residual_m2"]) for v in r.budget),1e-10)
        self.assertLess(r.budget[-1]["net_inflow_m2"],r.budget[next(i for i,v in enumerate(r.budget) if v["time_s"]==50)]["net_inflow_m2"])
    def test_one_cell_donor(self):
        h=torch.tensor([.02],dtype=torch.float64)
        q=torch.tensor([-2.,2.],dtype=torch.float64)
        torch.testing.assert_close(donor_limit(h,q,1,50),torch.tensor([-.5,.5],dtype=torch.float64))


    def test_reference_integration(self):
        import numpy as np
        from paper_benchmarks import TravellingWave
        a=TravellingWave(.03,1,.001,3600,.25)
        b=TravellingWave(.03,1,.001,3600,.125)
        self.assertLess(np.max(abs(a.h-np.interp(a.s,b.s,b.h))),1e-5)
        self.assertEqual(a.depth(4000,3600),0)
        self.assertEqual(a.stage(0),0)

    def test_2d_strip_and_rotation(self):
        from hydraulic_2d import simulate as grid
        z=torch.zeros((3,20),dtype=torch.float64)
        a=grid(z,5,.03,50,left_stage=lambda t:.3)
        b=simulate(z[0],5,.03,50,left_stage=lambda t:.3,cfl=.7/2**.5)
        torch.testing.assert_close(a.depth[1],b.depth,atol=1e-12,rtol=0)
        h=torch.full((10,10),.2,dtype=torch.float64)
        h[3:6,4:7]=.3
        a=grid(torch.zeros_like(h),5,.03,30,initial=h)
        b=grid(torch.zeros_like(h),5,.03,30,initial=h.T)
        torch.testing.assert_close(a.depth,b.depth.T,atol=1e-12,rtol=0)

    def test_2d_sources_and_rest(self):
        from hydraulic_2d import simulate as grid
        z=torch.arange(100,dtype=torch.float64).reshape(10,10)/1000
        a=grid(z,5,.03,30,initial=.5-z)
        torch.testing.assert_close(a.depth,.5-z,atol=1e-14,rtol=0)
        a=grid(torch.zeros_like(z),5,.03,10,source=lambda t:torch.ones_like(z)*.001)
        self.assertAlmostEqual(a.depth.sum().item()*25,25.,places=10)
        self.assertLess(max(abs(r["residual_m3"]) for r in a.budget),1e-10)


    def test_diffusive_small_slope_does_not_grow(self):
        h=torch.full((10,),.5,dtype=torch.float64)
        h[5]+=1e-10
        r=simulate(torch.zeros_like(h),5,.03,.1,initial=h,scheme="diffusive")
        self.assertLess((r.depth.max()-r.depth.min()).item(),1.1e-10)

    def test_2d_rejects_nonadvancing_controls(self):
        from hydraulic_2d import simulate as grid
        for step in (0.,-1.,float("nan"),float("inf")):
            with self.assertRaises(ValueError):
                grid(torch.zeros((2,2)),5,.03,10,max_dt=step)

if __name__=="__main__":unittest.main()

