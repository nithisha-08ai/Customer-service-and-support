document.addEventListener('DOMContentLoaded', () => {
    switchTab('dashboard');
    refreshData();
});

function switchTab(tabId) {
    document.querySelectorAll('.tab-content').forEach(el => el.classList.remove('active'));
    document.querySelectorAll('.nav-link').forEach(el => {
        el.classList.remove('bg-indigo-600', 'text-white');
        el.classList.add('hover:bg-slate-800', 'text-slate-300');
    });
    
    document.getElementById(`tab-${tabId}`).classList.add('active');
    
    const activeLink = document.getElementById(`nav-${tabId}`);
    activeLink.classList.remove('hover:bg-slate-800', 'text-slate-300');
    activeLink.classList.add('bg-indigo-600', 'text-white');
    
    const titles = {
        'dashboard': 'Dashboard Overview',
        'tickets': 'Support Tickets',
        'clusters': 'Issue Clusters',
        'knowledge-base': 'Published Articles'
    };
    document.getElementById('page-title').textContent = titles[tabId];
    
    if(tabId !== 'dashboard') {
        refreshData();
    }
}

async function refreshData() {
    try {
        const [clustersRes, articlesRes] = await Promise.all([
            fetch('/api/clusters'),
            fetch('/api/articles')
        ]);
        
        const clusters = await clustersRes.json();
        const articles = await articlesRes.json();
        
        document.getElementById('stat-clusters').textContent = clusters.length;
        document.getElementById('stat-articles').textContent = articles.length;
        
        renderClusters(clusters);
        renderArticles(articles);
        
        // Let's also fetch tickets for stats if needed
        // For now, let's just use clusters total to approximate or if we have a tickets endpoint
    } catch (e) {
        console.error("Error refreshing data:", e);
    }
}

function renderClusters(clusters) {
    const list = document.getElementById('clusters-list');
    list.innerHTML = '';
    
    if(clusters.length === 0) {
        list.innerHTML = `<p class="col-span-full text-slate-500">No clusters found. Try seeding data and running the clustering engine.</p>`;
        return;
    }
    
    clusters.forEach(c => {
        const btnHtml = c.article_generated 
            ? `<span class="text-green-600 font-medium text-sm flex items-center gap-1"><i data-lucide="check-circle" class="w-4 h-4"></i> Article Generated</span>`
            : `<button onclick="generateArticle(${c.id})" class="text-sm bg-slate-900 text-white px-3 py-1.5 rounded hover:bg-slate-800 transition shadow-sm w-full">Generate KB Article</button>`;
            
        list.innerHTML += `
            <div class="bg-white rounded-xl shadow-sm border border-slate-100 p-6 flex flex-col justify-between">
                <div>
                    <div class="flex justify-between items-start mb-2">
                        <h4 class="font-bold text-slate-800">${c.name}</h4>
                        <span class="bg-slate-100 text-slate-600 text-xs px-2 py-1 rounded font-medium">${c.ticket_count} tickets</span>
                    </div>
                    <p class="text-slate-500 text-sm mb-4 line-clamp-2">${c.description}</p>
                </div>
                <div>
                    ${btnHtml}
                </div>
            </div>
        `;
    });
    lucide.createIcons();
}

function renderArticles(articles) {
    const list = document.getElementById('articles-list');
    list.innerHTML = '';
    
    if(articles.length === 0) {
        list.innerHTML = `<p class="col-span-full text-slate-500">No articles generated yet.</p>`;
        return;
    }
    
    articles.forEach(a => {
        list.innerHTML += `
            <div class="bg-white rounded-xl shadow-sm border border-slate-100 p-6 flex flex-col justify-between hover:shadow-md transition">
                <div>
                    <h4 class="font-bold text-xl text-slate-800 mb-2">${a.title}</h4>
                    <p class="text-slate-500 text-sm mb-4">Generated successfully from clustered tickets.</p>
                </div>
                <div class="flex gap-2">
                    <a href="/api/articles/${a.id}/export" target="_blank" class="text-sm bg-indigo-50 text-indigo-700 px-4 py-2 rounded-lg font-medium hover:bg-indigo-100 transition shadow-sm inline-flex items-center gap-2">
                        <i data-lucide="external-link" class="w-4 h-4 inline-block"></i> View Article
                    </a>
                </div>
            </div>
        `;
    });
    lucide.createIcons();
}

async function runClustering() {
    alert("Starting clustering engine. This may take a moment.");
    try {
        await fetch('/api/cluster', { method: 'POST' });
        refreshData();
        alert("Clustering complete!");
    } catch(e) {
        alert("Error during clustering");
    }
}

async function generateArticle(clusterId) {
    const origText = document.event?.target?.textContent;
    alert("Generating article using AI. This requires analyzing tickets and writing content...");
    try {
        await fetch(`/api/generate-article/${clusterId}`, { method: 'POST' });
        refreshData();
        alert("Article Successfully Generated!");
    } catch(e) {
        alert("Failed to generate article.");
    }
}

async function seedData() {
    alert("Seeding data directly is implemented on backend. Please run `python seed_data.py` on your terminal for true mock data.");
}
