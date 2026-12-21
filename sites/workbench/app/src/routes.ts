export function workspaceHref(workspace: 'volumetric', query?: Record<string, string>) {
  const search = new URLSearchParams(query).toString();
  return '#/' + workspace + (search ? '?' + search : '');
}

export function workspaceUrl(workspace: 'volumetric', query?: Record<string, string>) {
  const url = new URL(location.href);
  url.hash = workspaceHref(workspace, query);
  return url;
}

export function workbenchRoute(hash: string) {
  return {workspace: hash.split('?')[0] === '#/volumetric' ? 'volumetric' : 'qualification'};
}
