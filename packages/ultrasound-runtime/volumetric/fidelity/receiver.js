// v0.2 remains a byte-pinned replay dependency. Require a unique insertion
// point so changes to the upstream shader cannot silently disable this fix.
import {display} from '../shaders.js';

export function substitute(program, anchor, replacement) {
  if (program.split(anchor).length !== 2) throw Error('Review the changed volumetric shader: ' + anchor);
  return program.replace(anchor, () => replacement);
}

// Clutter after a central ray has hit air must be independent of the hidden
// tissue. Retain the original display mask for uncoupled elements and gel.
export const interrupted = substitute(display, 'residual*=received.y*max(0.,tissueStyle.a);',
  'residual*=texelFetch(path,id,0).y<.5*airLoss ? 1. : received.y*max(0.,tissueStyle.a);');
