export const models = {
  quantum: ["Infinite square well","Well width (nm)",1,10,"Eₙ = ℏ²π²n²/(2mL²)", "Single free electron, zero potential inside the well and infinite barriers. The wavefunction vanishes at both walls."],
  spectra: ["Discrete power spectrum","Tone frequency (Hz)",1,63,"Pₖ = 2 |Σ xⱼ exp(−2πijk/N)|²/N²","Synthetic sinusoid sampled at 128 Hz for one second. Rectangular window, 1 Hz bin spacing. DC and Nyquist have unit weight."],
  defect: ["Wafer die yield","Failed dies",0,100,"Y = (N − F)/N","Illustrative lot of 100 tested dies. The plotted cumulative yield uses synthetic die order. Yield alone cannot identify a failure mechanism."],
  dimension: ["Planar basis rotation","Rotation (degrees)",0,180,"x′ = x cos θ − y sin θ, y′ = x sin θ + y cos θ","Active counterclockwise rotation in an orthonormal Cartesian frame. Length is invariant."],
  inference: ["Elastic modulus estimation","Applied stress at 1% strain (MPa)",10,200,"Ê = Σ εᵢσᵢ / Σ εᵢ²","Origin-constrained unweighted least squares on synthetic noiseless uniaxial stress observations. Confidence bounds require a measurement error model."],
  knowledge: ["Bragg equation notebook","Plane spacing (Å)",1,10,"2d sin θ = λ","First-order elastic diffraction. Wavelength sweep from 0.5 to 1.9 Å. Predicted scattering angles require a reflection with nonzero intensity."]
} as const;
export type Lab = keyof typeof models;
export function calculate(lab:Lab,p:number) {
  const grid=(n:number, fn:(i:number)=>[number,number])=>Array.from({length:n},(_,i)=>fn(i));
  switch(lab) {
    case "quantum": {
      const energy=0.0380998212*Math.PI**2/p**2;
      return {axes:["Position (nm)","Ground-state density (nm⁻¹)"],points:grid(101,i=>[p*i/100,2/p*Math.sin(Math.PI*i/100)**2]),result:energy,quantity:"Ground-state energy (eV)"};
    }
    case "spectra": {
      const signal=Array.from({length:128},(_,j)=>Math.sin(2*Math.PI*p*j/128));
      const points=grid(65,k=>{
        let re=0,im=0;
        signal.forEach((x,j)=>{const phase=2*Math.PI*k*j/128;re+=x*Math.cos(phase);im-=x*Math.sin(phase);});
        return [k,(k===0||k===64?1:2)*(re*re+im*im)/128**2];
      });
      return {axes:["Frequency (Hz)","Mean square per bin"],points,result:points.reduce((best,v)=>v[1]>best[1]?v:best)[0],quantity:"Dominant frequency (Hz)"};
    }
    case "defect": {
      let pass=0;
      const points=grid(100,i=>{if ((i*37)%100>=p) pass++;return [i+1,100*pass/(i+1)];});
      return {axes:["Tested die count","Cumulative yield (%)"],points,result:pass,quantity:"Final yield (%)"};
    }
    case "dimension": {
      const t=p*Math.PI/180;
      const points=grid(5,i=>{const x=[0,2,2,0,0][i],y=[0,0,1,1,0][i];return [x*Math.cos(t)-y*Math.sin(t),x*Math.sin(t)+y*Math.cos(t)];});
      return {axes:["Rotated x","Rotated y"],points,result:Math.hypot(...points[2]),quantity:"Diagonal length (model units)"};
    }
    case "inference": {
      const points=grid(11,i=>[i/1000,p*i/10]);
      return {axes:["Engineering strain","Stress (MPa)"],points,result:points.reduce((s,[x,y])=>s+x*y,0)/points.reduce((s,[x])=>s+x*x,0),quantity:"Estimated modulus (MPa)"};
    }
    case "knowledge": {
      const points=grid(101,i=>{const w=.5+1.4*i/100;return [w,360/Math.PI*Math.asin(w/(2*p))];});
      return {axes:["Wavelength (Å)","Scattering angle 2θ (degrees)"],points,result:360/Math.PI*Math.asin(1.5406/(2*p)),quantity:"2θ at λ = 1.5406 Å (degrees)"};
    }
  }
}
