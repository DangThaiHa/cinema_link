from analyze_data import *
best=max((r for r in read('runs') if r['method']=='Leiden'),key=lambda r:float(r['Q']))
ig.set_random_number_generator(random.Random(int(best['seed'])))
p=g.community_leiden(objective_function='modularity',n_iterations=-1)
assert abs(p.modularity-float(best['Q']))<1e-8
control={r['id']:int(r['community']) for r in read('../comparison/louvain/communities')}
rows=[]
for j,ids in enumerate(sorted(p,key=len,reverse=True),1):
    cores=g.induced_subgraph(ids).coreness()
    for i,h in zip(ids,cores):
        rows.append([nodes[i]['id'],name(i),control[nodes[i]['id']],j,h,int(h==max(cores)),len(ids)])
save('leiden_groups','id name original leiden local_core in_deepest_core size',rows)
print(best)
