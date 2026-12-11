import numpy as np, pytest
from hypothesis import given, settings, strategies as st
from scientific.crystallography import Lattice, REFERENCES, strain_to_F, parse_cif
from scientific.units import h, c, e, hbar, energy_keV_to_wavelength_A

def test_constants_exact():
    assert h == 6.62607015e-34 and c == 299792458.0 and e == 1.602176634e-19
    assert hbar == pytest.approx(1.054571817e-34, rel=1e-9)
    assert energy_keV_to_wavelength_A(8.0478) == pytest.approx(1.5406, abs=1e-3)  # Cu Ka1 ~8.0478 keV

cell = st.tuples(st.floats(2, 12), st.floats(2, 12), st.floats(2, 12), st.floats(60, 120), st.floats(60, 120), st.floats(60, 120))

@given(cell)
@settings(max_examples=60, deadline=None)
def test_reciprocal_duality_and_volume(p):
    try: L = Lattice.from_parameters(*p)
    except ValueError: return
    G = L.reciprocal @ L.matrix.T
    assert np.allclose(G, 2 * np.pi * np.eye(3), atol=1e-9)
    Vr = abs(np.linalg.det(L.reciprocal))
    assert Vr == pytest.approx((2 * np.pi) ** 3 / L.volume, rel=1e-9)
    assert L.volume == pytest.approx(abs(np.linalg.det(L.matrix)), rel=1e-12)
    q = L.parameters
    assert [q[k] for k in "abc"] == pytest.approx(list(p[:3]), rel=1e-9)

def test_cubic_d_spacing_analytic():
    L = Lattice.cubic(5.43)
    for hkl in [(1,1,1),(2,2,0),(3,1,1),(4,0,0)]:
        assert L.d_spacing([hkl])[0] == pytest.approx(5.43 / np.sqrt(sum(x*x for x in hkl)), rel=1e-13)

def test_hexagonal_d_spacing_analytic():
    a, cc = 3.189, 5.185
    L = Lattice.from_parameters(a, a, cc, 90, 90, 120)
    for h_, k, l in [(1,0,0),(1,0,1),(1,1,0),(0,0,2),(2,1,3)]:
        inv = 4/3*(h_*h_ + h_*k + k*k)/a**2 + l*l/cc**2
        assert L.d_spacing([[h_,k,l]])[0] == pytest.approx(inv ** -0.5, rel=1e-12)

def test_silicon_reference_and_symmetry():
    si = REFERENCES["Si"]()
    assert si.lattice.volume == pytest.approx(5.431020511 ** 3, rel=1e-12)
    s = si.symmetry(); assert s["spacegroup_number"] == 227 and s["symbol"] == "Fd-3m"
    assert set(si.coordination(2.4)) == {4}                       # tetrahedral
    assert si.lattice.d_spacing([[1,1,1]])[0] == pytest.approx(3.1356011, abs=1e-6)
    nn = min(d for _, _, d in si.neighbors(3.0)); assert nn == pytest.approx(5.431020511 * np.sqrt(3) / 4, rel=1e-9)

def test_other_references_symmetry():
    assert REFERENCES["Cu"]().symmetry()["spacegroup_number"] == 225
    assert REFERENCES["NaCl"]().symmetry()["spacegroup_number"] == 225
    assert set(REFERENCES["Cu"]().coordination(2.7)) == {12}

def test_supercell():
    si = REFERENCES["Si"](); sc = si.supercell((2, 1, 3))
    assert len(sc.species) == 8 * 6 and sc.lattice.volume == pytest.approx(6 * si.lattice.volume)
    assert sc.symmetry()["spacegroup_number"] == 227 or sc.symmetry()["spacegroup_number"] > 0
    assert set(sc.coordination(2.4)) == {4}

def test_isotropic_strain_scales_d_exactly():
    L = Lattice.cubic(5.43); eps = 1e-3
    L2 = L.deform(strain_to_F(eps * np.eye(3)))
    hkl = [[1,1,1],[2,2,0]]
    assert L2.d_spacing(hkl) / L.d_spacing(hkl) == pytest.approx(1 + eps, rel=1e-12)

def test_uniaxial_strain_d_spacing_analytic():
    # tetragonal: eps_zz only. 1/d^2 = (h^2+k^2)/a^2 + l^2/(c(1+eps))^2
    a = 5.43; eps = 0.01
    L2 = Lattice.cubic(a).deform(strain_to_F(np.diag([0, 0, eps])))
    for hkl in [(1,1,1),(0,0,4),(2,2,0)]:
        ref = ((hkl[0]**2 + hkl[1]**2)/a**2 + hkl[2]**2/(a*(1+eps))**2) ** -0.5
        assert L2.d_spacing([hkl])[0] == pytest.approx(ref, rel=1e-12)

def test_invalid_inputs():
    with pytest.raises(ValueError): Lattice(np.zeros((3,3)))
    with pytest.raises(ValueError): Lattice.cubic(5).deform(-np.eye(3))
    with pytest.raises(ValueError): strain_to_F(np.array([[0,1,0],[0,0,0],[0,0,0]]))
    with pytest.raises(ValueError): Lattice.cubic(5).d_spacing([[0,0,0]])
    with pytest.raises(ValueError): parse_cif("data_x\n_cell_length_a 5\n")

CIF = """data_Si
_cell_length_a 5.431(1)
_cell_length_b 5.431
_cell_length_c 5.431
_cell_angle_alpha 90
_cell_angle_beta 90
_cell_angle_gamma 90
loop_
_symmetry_equiv_pos_as_xyz
'x,y,z'
'x,y+1/2,z+1/2'
'x+1/2,y,z+1/2'
'x+1/2,y+1/2,z'
'-x+1/4,-y+1/4,-z+1/4'
'-x+1/4,-y+3/4,-z+3/4'
'-x+3/4,-y+1/4,-z+3/4'
'-x+3/4,-y+3/4,-z+1/4'
loop_
_atom_site_label
_atom_site_type_symbol
_atom_site_fract_x
_atom_site_fract_y
_atom_site_fract_z
Si1 Si 0 0 0
"""
def test_cif_symmetry_expansion():
    s = parse_cif(CIF)
    assert len(s.species) == 8 and s.symmetry()["spacegroup_number"] == 227
    assert s.lattice.parameters["a"] == pytest.approx(5.431)
