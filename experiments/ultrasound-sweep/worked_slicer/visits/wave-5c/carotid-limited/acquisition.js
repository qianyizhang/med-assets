import { createAcquisition as createRegistered } from './wave5c-slicer-registered.js';
import { dopplerDecorator } from './wave5c-worked-doppler.js';

export function createAcquisition(record) {
  return createRegistered(record, { decorateScan: dopplerDecorator() });
}
