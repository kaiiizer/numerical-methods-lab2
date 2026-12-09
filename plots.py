import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt


def figures(rows, histories, root, functions, methods):
    root.mkdir(exist_ok=True)
    from matplotlib.ticker import NullLocator
    plt.rcParams.update({"font.family":"Times New Roman", "font.size":12,
                         "legend.frameon":False, "axes.spines.top":False, "axes.spines.right":False})
    styles = [("-", "s"), ("--","^"), (":","o"), ("-.","D")]

    def line(ax, xs, ys, method):
        i = list(methods).index(method)
        ls, marker = styles[i]
        label = "Золотое сечение" if method == "Золотое" else method
        ax.plot(xs, ys, color="black", ls=ls, marker=marker, ms=3.5, lw=1.2, label=label)

    def save(fig, name):
        fig.tight_layout()
        fig.savefig(root/(name+".png"), dpi=200, bbox_inches="tight")
        plt.close(fig)

    for metric, label in (("length", "Длина отрезка"), ("ratio", "Новая длина / прежняя длина")):
        fig, ax = plt.subplots(figsize=(7.2, 2.65))
        for row,h in zip(rows,histories):
            if (row["group"],row["fn"],row["eps"]) != ("точность","f3",1e-4) or row["method"]=="Сетка":
                continue
            lengths = [4]+[v["b"]-v["a"] for v in h]
            ys = lengths if metric == "length" else [v/u for u,v in zip(lengths,lengths[1:])]
            offset = 0 if metric == "length" else 1
            line(ax,range(offset,offset+len(ys)),ys,row["method"])
        ax.set(xlabel="Номер шага", ylabel=label,xticks=[0,5,10,15,20])
        ax.legend(fontsize=10)
        save(fig,metric)

    fig,ax=plt.subplots(figsize=(7.2,3.1))
    for method in methods:
        rs=[r for r in rows if r["group"]=="точность" and r["fn"]=="f3" and r["method"]==method and r["nf"]]
        line(ax,range(len(rs)),[r["nf"] for r in rs],method)
    ax.set(xlabel="Требуемая точность",ylabel="Число вычислений",yscale="log")
    ax.set_xticks([0,1,2],["0,01","0,0001","0,000001"])
    ax.set_yticks([10,100,1000,10000,100000],["10","100","1000","10000","100000"])
    ax.yaxis.set_minor_locator(NullLocator())
    ax.legend(fontsize=10)
    save(fig,"cost")

    for fn in ("f3","f6"):
        fig,axs=plt.subplots(1,3,figsize=(9,3.3))
        for ax,metric,label in zip(axs,("L","Ex","Ef"),("Длина отрезка","Ошибка по x","Ошибка по функции")):
            for method in methods:
                rs=[r for r in rows if (r["group"],r["fn"],r["method"])==("бюджет",fn,method)]
                line(ax,[r["nf"] for r in rs],[r[metric] for r in rs],method)
            ax.set(title=label, xlabel="Вычисления", xticks=[10,20,40])
            ax.ticklabel_format(axis="y",style="plain",useOffset=False)
        handles,labels=axs[0].get_legend_handles_labels()
        fig.legend(handles,labels,ncol=4,loc="upper center",fontsize=10)
        fig.tight_layout(rect=[0,0,1,.87])
        fig.savefig(root/("budget_"+fn+".png"),dpi=200,bbox_inches="tight")
        plt.close(fig)

    fig,axs=plt.subplots(1,2,figsize=(8,3))
    for ax,a,cap in zip(axs,(-2.,.5),("От −2 до 2","От 0,5 до 2")):
        xs=[a+(2-a)*i/900 for i in range(901)]
        ax.plot(xs,[functions["g"][0](x) for x in xs],color="black",lw=1.4)
        ax.plot(1.2,0,"ko",ms=4)
        ax.set(title=cap,xlabel="x",ylabel="Значение функции")
    save(fig,"g")
