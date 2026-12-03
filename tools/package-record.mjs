// The standalone Node recipe and witness entry points read single-lineage packages.
export function singlePackageAsset(document) {
  if (document?.schemaVersion !== 2 || 'assetId' in document ||
      !Array.isArray(document.assets) || document.assets.length !== 1 ||
      typeof document.assets[0]?.assetId !== 'string' || !document.assets[0].assetId.trim()) {
    throw new Error('Expected one asset in an explicit schemaVersion 2 package');
  }
  return document.assets[0];
}
