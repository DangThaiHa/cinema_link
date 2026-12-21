def leiden_groups(graph,pr):
    import igraph as ig,random
    ids=sorted(pr,key=lambda k:(-pr[k],k))
    index={k:i for i,k in enumerate(ids)}
    g=ig.Graph(len(ids),[(index[a],index[b]) for a,b in graph.edges()]).simplify()
    def trial(seed):
        ig.set_random_number_generator(random.Random(seed))
        return g.community_leiden(objective_function='modularity',n_iterations=-1)
    best=max(map(trial,range(10)),key=lambda p:p.modularity)
    return [{ids[i] for i in group} for group in sorted(best,key=len,reverse=True)]
