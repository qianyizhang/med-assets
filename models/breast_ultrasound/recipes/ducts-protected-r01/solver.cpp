#include <algorithm>
#include <array>
#include <cmath>
#include <cstdint>
#include <cstdio>
#include <limits>
#include <queue>
#include <stdexcept>
#include <tuple>
#include <unordered_map>
#include <unordered_set>
#include <utility>
#include <vector>

using Index = std::int32_t;
using Face = std::array<Index, 3>;
using V2 = std::array<double, 2>;
using V3 = std::array<double, 3>;
using M4 = std::array<double, 16>;
using Draw = int (*)(void*, int, int*, const void*, int, int, int, void*);
using RunStats = std::array<std::int64_t, 16>;

struct Raster {
    Draw polygon;
    void* image;
    std::uint8_t** rows;
    int width, height;

    template<class Count>
    void visit(int phase, const std::array<V2, 3>& t, const Count& count) const {
        double x0 = std::min({t[0][0], t[1][0], t[2][0]});
        double x1 = std::max({t[0][0], t[1][0], t[2][0]});
        double y0 = std::min({t[0][1], t[1][1], t[2][1]});
        double y1 = std::max({t[0][1], t[1][1], t[2][1]});
        if (phase == 0) {
            int left = std::nearbyint(x0), top = std::nearbyint(y0);
            int w = std::nearbyint(x1) - left + 1, h = std::nearbyint(y1) - top + 1;
            if (left < 0 || top < 0 || left + w > width || top + h > height)
                throw std::runtime_error("Legacy raster scratch too small");
            int xy[6];
            for (int i = 0; i < 3; ++i) {
                xy[2*i] = std::nearbyint(t[i][0]);
                xy[2*i+1] = std::nearbyint(t[i][1]);
            }
            for (int y = top; y < top+h; ++y) std::fill(rows[y]+left, rows[y]+left+w, 0);
            int ink = 255;
            if (polygon(image, 3, xy, &ink, 1, 0, 0, nullptr) < 0) throw std::runtime_error("Pillow polygon failed");
            for (int y = top; y < top+h; ++y)
                for (int x = left; x < left+w; ++x)
                    if (rows[y][x]) count(x, y);
            return;
        }
        double offset = phase == 2 ? 0.5 : 0.0;
        int left = std::ceil(x0 - offset), right = std::floor(x1 - offset);
        int top = std::ceil(y0 - offset), bottom = std::floor(y1 - offset);
        const double area = (t[1][0]-t[0][0])*(t[2][1]-t[0][1]) - (t[1][1]-t[0][1])*(t[2][0]-t[0][0]);
        if (area == 0) return;
        for (int y = top; y <= bottom; ++y) {
            double at_y = y + offset;
            for (int x = left; x <= right; ++x) {
                double at_x = x + offset;
                bool inside = true;
                for (int i = 0; i < 3; ++i) {
                    const auto& a = t[i];
                    const auto& b = t[(i+1)%3];
                    double edge = (b[0]-a[0])*(at_y-a[1]) - (b[1]-a[1])*(at_x-a[0]);
                    if (area > 0 ? edge < 0 : edge > 0) { inside = false; break; }
                }
                if (inside) count(x, y);
            }
        }
    }
};

struct Guard {
    int w, h, phase;
    const Raster& raster;
    const V2* positions;
    std::vector<std::uint16_t> counts;
    std::vector<std::uint8_t> flags, support;
    std::vector<int> neighbors;
    std::vector<int> changes, touched;
    std::vector<std::pair<int, int>> toggles;

    Guard(int w, int h, int phase, const Raster& raster, const V2* positions)
        : w(w), h(h), phase(phase), raster(raster), positions(positions),
          counts(w*h), flags(w*h), support(w*h), changes(w*h) {
        for (int y = -3; y <= 3; ++y)
            for (int x = -3; x <= 3; ++x)
                if (x*x + y*y < 16) neighbors.push_back(y*w + x);
    }

    template<class Count>
    void visit(Face t, const V2* p, const Count& update) const {
        raster.visit(phase, {p[t[0]], p[t[1]], p[t[2]]}, [&](int x, int y) {
            if (x < 4 || y < 4 || x >= w-4 || y >= h-4) throw std::runtime_error("Projection guard spacing violated");
            update(y*w+x);
        });
    }

    bool outline(int i) const {
        return counts[i] && !(counts[i-1] && counts[i+1] && counts[i-w] && counts[i+w]);
    }

    void initialize(const Face* dense, int dense_count, const V2* reference, const std::vector<Face>& current) {
        for (int f = 0; f < dense_count; ++f)
            visit(dense[f], reference, [&](int i) { ++counts[i]; });
        for (int i = 0; i < w*h; ++i) {
            if (!outline(i)) continue;
            flags[i] |= 1;
            for (int offset : neighbors) flags[i+offset] |= 2;
        }
        std::fill(counts.begin(), counts.end(), 0);
        for (Face f : current)
            visit(f, positions, [&](int i) { ++counts[i]; });
        for (int i = 0; i < w*h; ++i) {
            if (!outline(i)) continue;
            if (!(flags[i] & 2)) throw std::runtime_error("Packed source has unmatched boundary");
            for (int offset : neighbors)
                if (flags[i+offset] & 1) ++support[i+offset];
        }
        for (int i = 0; i < w*h; ++i)
            if ((flags[i] & 1) && !support[i]) throw std::runtime_error("Packed source lacks boundary support");
    }

    void delta(int i, int amount) {
        constexpr int touched_flag = 1<<22;
        if (!changes[i]) {
            touched.push_back(i);
            changes[i] = touched_flag;
        }
        changes[i] += amount;
    }

    bool apply(const std::vector<Face>& remove, const std::vector<Face>& insert) {
        constexpr int touched_flag = 1<<22;
        for (Face face : remove) visit(face, positions, [&](int i){ delta(i,-1); });
        for (Face face : insert) visit(face, positions, [&](int i){ delta(i,1); });
        std::vector<int> boundary;
        for (int i : touched) {
            int change = changes[i]-touched_flag;
            if (change < -static_cast<int>(counts[i])) throw std::runtime_error("Negative projected support");
            if ((counts[i] != 0) != (counts[i] + change != 0)) {
                boundary.insert(boundary.end(), {i, i-1, i+1, i-w, i+w});
            }
        }
        std::sort(boundary.begin(), boundary.end());
        boundary.erase(std::unique(boundary.begin(), boundary.end()), boundary.end());
        toggles.clear();
        for (int i : boundary) toggles.emplace_back(i, outline(i));
        for (int i : touched) counts[i] += changes[i] - touched_flag;
        bool accepted = true;
        for (auto& entry : toggles) {
            auto [i, previous] = entry;
            const int next = outline(i);
            entry.second = next - previous;
            if (next && !(flags[i] & 2)) accepted = false;
            if (entry.second)
                for (int offset : neighbors)
                    if (flags[i+offset] & 1) support[i+offset] += entry.second;
        }
        if (accepted) {
            for (const auto& [i, sign] : toggles) {
                if (sign != -1) continue;
                for (int offset : neighbors)
                    if ((flags[i+offset] & 1) && support[i+offset] == 0) accepted = false;
            }
        }
        if (!accepted) {
            for (int i : touched) counts[i] -= changes[i] - touched_flag;
            for (const auto& [i, sign] : toggles)
                if (sign)
                    for (int offset : neighbors)
                        if (flags[i+offset] & 1) support[i+offset] -= sign;
        }
        for (int i : touched) changes[i] = 0;
        touched.clear();
        return accepted;
    }
};

V3 subtract(V3 a, V3 b) { return {a[0]-b[0], a[1]-b[1], a[2]-b[2]}; }
V3 cross(V3 a, V3 b) { return {a[1]*b[2]-a[2]*b[1], a[2]*b[0]-a[0]*b[2], a[0]*b[1]-a[1]*b[0]}; }
double dot(V3 a, V3 b) { return a[0]*b[0] + a[1]*b[1] + a[2]*b[2]; }
V3 normal(Face f, const V3* p) { return cross(subtract(p[f[1]],p[f[0]]), subtract(p[f[2]],p[f[0]])); }

struct Bounds {
    V3 lo, hi;
    bool overlaps(const Bounds& other) const {
        for (int j=0; j<3; ++j) if (lo[j]>other.hi[j] || other.lo[j]>hi[j]) return false;
        return true;
    }
};

Bounds bound(Face f, const V3* p) {
    Bounds result{};
    for (int j=0; j<3; ++j) {
        result.lo[j] = std::min({p[f[0]][j], p[f[1]][j], p[f[2]][j]});
        result.hi[j] = std::max({p[f[0]][j], p[f[1]][j], p[f[2]][j]});
    }
    return result;
}

int largest_axis(V3 v) {
    int best = 0;
    for (int j=1; j<3; ++j) if (std::abs(v[j]) > std::abs(v[best])) best=j;
    return best;
}

std::array<double,2> interval(Face f, const std::array<double,3>& d, int axis, const V3* p) {
    double lo = std::numeric_limits<double>::infinity(), hi = -lo;
    auto take = [&](double value){ lo=std::min(lo,value); hi=std::max(hi,value); };
    for (int i=0; i<3; ++i) {
        int j=(i+1)%3;
        if (d[i]==0) take(p[f[i]][axis]);
        if ((d[i]<0 && d[j]>0) || (d[i]>0 && d[j]<0)) {
            double coordinate = (p[f[j]][axis]*d[i] - p[f[i]][axis]*d[j]) / (d[i]-d[j]);
            take(coordinate);
        }
    }
    return {lo,hi};
}

bool crossing(Face a, Face b, const V3* p) {
    int shared=0;
    for (Index i:a) for (Index j:b) if (i==j) ++shared;
    if (shared>=2) return shared==3;
    V3 na=normal(a,p), nb=normal(b,p);
    std::array<double,3> da, db;
    for (int i=0; i<3; ++i) {
        da[i]=dot(nb,subtract(p[a[i]],p[b[0]]));
        db[i]=dot(na,subtract(p[b[i]],p[a[0]]));
        if (std::abs(da[i])<1e-12) da[i]=0;
        if (std::abs(db[i])<1e-12) db[i]=0;
    }
    auto separates=[](const auto& values){
        return *std::min_element(values.begin(),values.end())>0 || *std::max_element(values.begin(),values.end())<0;
    };
    if (separates(da) || separates(db)) return false;
    V3 direction=cross(na,nb);
    if (dot(direction,direction)==0) {
        if (da[0] != 0 || da[1] != 0 || da[2] != 0) return false;
        // The coplanar separating-axes test excludes only positive area.
        for (Face f : {a,b}) for (int i=0; i<3; ++i) {
            V3 axis=cross(na,subtract(p[f[(i+1)%3]],p[f[i]]));
            std::array<double,3> aa,bb;
            for(int j=0;j<3;++j){ aa[j]=dot(axis,subtract(p[a[j]],p[f[i]])); bb[j]=dot(axis,subtract(p[b[j]],p[f[i]])); }
            double l=std::max(*std::min_element(aa.begin(),aa.end()),*std::min_element(bb.begin(),bb.end()));
            double r=std::min(*std::max_element(aa.begin(),aa.end()),*std::max_element(bb.begin(),bb.end()));
            if (r-l<=1e-10) return false;
        }
        return true;
    }
    int axis=largest_axis(direction);
    auto ia=interval(a,da,axis,p), ib=interval(b,db,axis,p);
    return std::min(ia[1],ib[1])-std::max(ia[0],ib[0]) > 1e-8;
}

using Key = std::int64_t;
struct Grid {
    const V3* points;
    const std::vector<Face>& faces;
    std::vector<Bounds> bounds;
    std::vector<int> marks;
    int epoch=0;
    std::unordered_map<Key,std::unordered_set<int>> cells;

    Grid(const V3* points, const std::vector<Face>& faces) :
        points(points), faces(faces), bounds(faces.size()), marks(faces.size()) {
        for(int i=0;i<static_cast<int>(faces.size());++i) add(i);
    }

    template<class F>
    void within(Bounds b, const F& call) {
        auto cell=[](double x){ return static_cast<int>(std::floor(x*0.8)) + 8192; };
        for(int x=cell(b.lo[0]);x<=cell(b.hi[0]);++x)
            for(int y=cell(b.lo[1]);y<=cell(b.hi[1]);++y)
                for(int z=cell(b.lo[2]);z<=cell(b.hi[2]);++z)
                    call((static_cast<Key>(x)<<32) | (static_cast<Key>(y)<<16) | z);
    }

    void add(int f) {
        bounds[f]=bound(faces[f],points);
        within(bounds[f],[&](Key key){ cells[key].insert(f); });
    }

    void remove(int f) {
        within(bounds[f],[&](Key key){ cells.at(key).erase(f); });
    }

    bool clear(const std::vector<Face>& insert, const std::unordered_set<int>& changing) {
        for (std::size_t i=0;i<insert.size();++i) {
            Face f=insert[i];
            Bounds b=bound(f,points);
            ++epoch;
            bool clean=true;
            within(b,[&](Key key) {
                auto found=cells.find(key);
                if (!clean || found==cells.end()) return;
                for (int j:found->second) {
                    if (marks[j]==epoch || changing.contains(j)) continue;
                    marks[j]=epoch;
                    if (b.overlaps(bounds[j]) && crossing(f,faces[j],points)) { clean=false; return; }
                }
            });
            if (!clean) return false;
            for (std::size_t j=0;j<i;++j)
                if (b.overlaps(bound(insert[j],points)) && crossing(f,insert[j],points)) return false;
        }
        return true;
    }
};

struct Edge {
    double cost;
    Index u, v, a, b;
    bool operator>(const Edge& e) const { return std::tie(cost,u,v,a,b) > std::tie(e.cost,e.u,e.v,e.a,e.b); }
};

struct Reducer {
    const V3* points;
    const std::uint8_t* locks;
    const std::uint8_t* planes;
    std::vector<Face> faces;
    std::vector<M4> quadric;
    std::vector<std::unordered_set<int>> incident;
    std::vector<V3> normals;
    std::vector<Index> epochs;
    std::vector<bool> live;
    std::priority_queue<Edge,std::vector<Edge>,std::greater<Edge>> queue;
    std::vector<Guard> guards;
    Grid grid;
    RunStats stats{};

    Reducer(int n, int m, const V3* points, const Face* input, const M4* quadratic,
            const std::uint8_t* locks, const std::uint8_t* planes) :
        points(points), locks(locks), planes(planes), faces(input,input+m), quadric(quadratic,quadratic+n),
        incident(n), normals(m), epochs(n), live(m,true), grid(points,faces) {
        for (int index=0;index<m;++index) {
            Face f=faces[index];
            V3 n=normal(f,points);
            const double length=std::sqrt(dot(n,n));
            for (auto& component:n) component/=length;
            normals[index]=n;
            for (Index vertex:f) incident[vertex].insert(index);
        }
    }

    std::unordered_set<Index> neighbors(Index v) {
        std::unordered_set<Index> out;
        for (int i:incident[v]) for (Index p:faces[i]) if (p!=v) out.insert(p);
        return out;
    }

    void offer(Index u, Index v) {
        if (locks[u] || planes[u]!=planes[v]) return;
        const V3 p=points[v];
        const std::array<double,4> h={p[0],p[1],p[2],1};
        double cost=0;
        for (int i=0;i<4;++i) for (int j=0;j<4;++j)
            cost+=h[i]*h[j]*(quadric[u][i*4+j]+quadric[v][i*4+j]);
        queue.push({std::max(0.0,cost),u,v,epochs[u],epochs[v]});
    }

    int reduce(int target) {
        int count=static_cast<int>(faces.size());
        auto enqueue_remaining=[&](){
            for (Index u=0;u<static_cast<Index>(incident.size());++u)
                for (Index v:neighbors(u)) offer(u,v);
        };
        enqueue_remaining();
        while (count>target) {
            if (queue.empty()) {
                if (stats[8] != 0) break;
                // Remote projected overlap support may change under other
                // accepted contractions. Reconsider each surviving link once.
                ++stats[8];
                enqueue_remaining();
                if (queue.empty()) break;
            }
            Edge entry=queue.top();
            queue.pop();
            Index u=entry.u,v=entry.v;
            if (entry.a!=epochs[u] || entry.b!=epochs[v] || incident[u].empty() || incident[v].empty()) continue;
            ++stats[0];
            std::vector<int> shared, replace;
            for (int id:incident[u]) (incident[v].contains(id)?shared:replace).push_back(id);
            if (shared.size()!=2) { ++stats[1]; continue; }
            auto nu=neighbors(u), nv=neighbors(v);
            int both=0;
            for (Index w:nu) if (nv.contains(w)) ++both;
            if (both!=2) { ++stats[1]; continue; }
            std::sort(shared.begin(),shared.end());
            std::sort(replace.begin(),replace.end());
            std::vector<Face> remove, insert;
            remove.reserve(incident[u].size());
            insert.reserve(replace.size());
            for (int id:shared) remove.push_back(faces[id]);
            bool okay=true;
            for (int id:replace) {
                Face f=faces[id];
                remove.push_back(f);
                for (auto& g:f) if (g==u) g=v;
                V3 n=normal(f,points);
                double length=std::sqrt(dot(n,n));
                if (length<1e-10 || dot(n,normals[id])<=0.1*length) { okay=false; break; }
                insert.push_back(f);
            }
            if (!okay) { ++stats[2]; continue; }
            if (!grid.clear(insert,incident[u])) { ++stats[3]; continue; }
            std::size_t checked=0;
            for (;checked<guards.size();++checked) {
                if (!guards[checked].apply(remove,insert)) break;
            }
            if (checked<guards.size()) {
                ++stats[4+guards[checked].phase];
                for (std::size_t j=0;j<checked;++j)
                    if (!guards[j].apply(insert,remove)) throw std::runtime_error("Projection rollback failed");
                continue;
            }
            for (int id:incident[u]) grid.remove(id);
            for (int id:shared) {
                live[id]=false;
                for (Index vertex:faces[id]) if (vertex!=u) incident[vertex].erase(id);
            }
            for (std::size_t i=0;i<replace.size();++i) {
                int id=replace[i];
                faces[id]=insert[i];
                incident[v].insert(id);
                grid.add(id);
            }
            incident[u].clear();
            for (int i=0;i<16;++i) quadric[v][i]+=quadric[u][i];
            ++epochs[v];
            count-=2;
            ++stats[7];
            if ((stats[7]%5000)==0) {
                std::fprintf(stderr,"faces=%d after %lld accepted contractions, %lld trials\n", count, stats[7], stats[0]);
                std::fflush(stderr);
            }
            auto around=neighbors(v);
            for (Index vertex:around) {
                offer(v,vertex);
                offer(vertex,v);
                for (Index corner:neighbors(vertex)) if (around.contains(corner)) offer(vertex,corner);
            }
        }
        return count;
    }
};

extern "C" int reduce(int n, int m, const V3* points, const Face* faces, const M4* quadric,
                       const std::uint8_t* locks, const std::uint8_t* planes,
                       int source_n, int source_m, const Face* dense, const V2* reference,
                       int views, const std::int32_t* sizes, const V2* positions,
                       void* draw, void* image, std::uint8_t** rows, int width, int height,
                       int target, Face* output, std::int64_t* stats) {
    try {
        Raster raster{reinterpret_cast<Draw>(draw),image,rows,width,height};
        Reducer reduction(n,m,points,faces,quadric,locks,planes);
        reduction.guards.reserve(views*3);
        for (int phase=0;phase<3;++phase)
            for (int view=0;view<views;++view) {
                reduction.guards.emplace_back(sizes[2*view],sizes[2*view+1],phase,raster,positions+view*n);
                reduction.guards.back().initialize(dense,source_m,reference+view*source_n,reduction.faces);
            }
        std::fprintf(stderr,"initialized all %d projected guards\n",views*3);
        int count=reduction.reduce(target);
        int cursor=0;
        for (int f=0;f<m;++f) if (reduction.live[f]) output[cursor++]=reduction.faces[f];
        if (cursor!=count) throw std::runtime_error("Solver face accounting mismatch");
        std::copy(reduction.stats.begin(),reduction.stats.end(),stats);
        return count;
    } catch(const std::exception& e) {
        std::fprintf(stderr,"solver assertion: %s\n",e.what());
        return -1;
    }
}
