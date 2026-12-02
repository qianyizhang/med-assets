"""Identify exact cap-to-wall seams and incident triangles in decoded native geometry."""
import numpy as np
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components

from source_replay import identity


def clean_stock(vertices, faces):
    vertices, inverse = np.unique(vertices, axis=0, return_inverse=True)
    faces = inverse[faces]
    triangles = vertices[faces]
    area = np.cross(triangles[:,1]-triangles[:,0],triangles[:,2]-triangles[:,0])
    return vertices, faces[np.linalg.norm(area,axis=1)>0]


def directed_keys(vertices, faces):
    result = set()
    for triangle in vertices[faces].astype('<f4'):
        rows = tuple(map(tuple, triangle.tolist()))
        first = min(range(3), key=rows.__getitem__)
        result.add(rows[first:] + rows[:first])
    return result


def face_identity(keys):
    return identity(np.asarray(sorted(keys),dtype='<f4').tobytes())


def cap_rings(vertices, faces, planes, scale, tolerance):
    locked = np.zeros(len(vertices), dtype=bool)
    detail = []
    for z in planes:
        in_plane = abs(vertices[:,2].astype(float)*scale-z) <= tolerance
        cap = in_plane[faces].all(axis=1)
        seam = np.intersect1d(faces[cap], faces[~cap])
        assert len(seam)>0 and in_plane[seam].all()
        rows = faces[cap][:,[[0,1],[1,2],[2,0]]].reshape(-1,2)
        edges,count = np.unique(np.sort(rows,axis=1),axis=0,return_counts=True)
        rim = edges[count==1]
        assert np.array_equal(np.unique(rim),seam)
        mapped=np.searchsorted(seam,rim)
        graph=coo_matrix((np.ones(len(mapped)),mapped.T),shape=(len(seam),len(seam))).tocsr()
        sizes=np.bincount(mapped.flat,minlength=len(seam))
        assert np.all(sizes==2)
        n, labels = connected_components(graph,directed=False)
        touching=np.isin(faces,seam).any(axis=1)
        locked[np.unique(faces[touching])]=True
        selected=faces[touching]
        keys=directed_keys(vertices,selected)
        rows_out={'zMm':z,'capTriangles':int(cap.sum()), 'seamVertices':len(seam),'components':n,
                  'componentVertexCounts':sorted(np.bincount(labels).tolist()),'incidentTriangles':len(selected),
                  'directedIncidentFaces':face_identity(keys)}
        detail.append((rows_out,seam,selected,keys))
    return locked, detail


def historical_support(raw_vertices, raw_faces, cleaned_v, cleaned_f, witnesses):
    """Preserve every prior failed stock witness, including any coplanar interior point."""
    support=set()
    coords = {tuple(row):i for i,row in enumerate(cleaned_v.tolist())}
    for witness in witnesses:
        i=witness['inputIndex']
        if witness['kind']=='vertex':
            rows=[raw_vertices[i]]
        else:
            rows=raw_vertices[raw_faces[i-len(raw_vertices)]]
        support.update(coords[tuple(row)] for row in rows)
    involved=np.isin(cleaned_f,list(support)).any(axis=1)
    selected=cleaned_f[involved]
    fixed=np.unique(selected)
    keys=directed_keys(cleaned_v,selected)
    info={'historicalWitnesses':len(witnesses),'matchedSupportVertices':len(support),
          'incidentTriangles':len(selected),'directedIncidentFaces':face_identity(keys)}
    return fixed, info
