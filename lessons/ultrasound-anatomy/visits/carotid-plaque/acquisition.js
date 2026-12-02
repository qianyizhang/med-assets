import { createAcquisition as createRegisteredAcquisition } from './wave5c-slicer-registered.js';
import { dopplerDecorator } from './wave5c-worked-doppler.js';

export function createAcquisition(record) {
  return createRegisteredAcquisition(record, { decorateScan: dopplerDecorator() });
}
