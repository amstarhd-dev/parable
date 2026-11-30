"""Read coefficients from the actual frozen preamp and audit denominator sensitivity."""
import csv
import sys

import numpy as np


reader=csv.DictReader(sys.stdin)
out=csv.writer(sys.stdout,lineterminator='\n')
out.writerow(('rate','distortion','order','max_pole_f64','max_pole_rounded_f32',
              'denominator_relative_DC_cancellation','relative_DC_denominator_error_f32'))
for entry in reader:
    order=int(entry['order'])
    coeff=np.array([float(entry['a'+str(i)]) for i in range(order+1)],dtype=np.float64)
    poles=max(abs(np.roots(coeff)))
    fp32=coeff.astype(np.float32).astype(np.float64)
    rounded=max(abs(np.roots(fp32)))
    out.writerow((entry['rate'],entry['distortion'],order,poles,rounded,
                  np.sum(abs(coeff))/abs(np.sum(coeff)), abs(np.sum(fp32)/np.sum(coeff)-1)))
