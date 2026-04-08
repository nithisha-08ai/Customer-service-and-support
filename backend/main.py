import uvicorn
from fastapi import FastAPI, Depends, BackgroundTasks, File, UploadFile, Request, Form
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import HTMLResponse, JSONResponse
from fastapi.staticfiles import StaticFiles
from sqlalchemy.orm import Session
from typing import List
import json
import os

from database import engine, get_db, Base
import models
from llm_service import extract_issue_and_resolution, generate_knowledge_base_article
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.cluster import DBSCAN
import numpy as np

# Create the database tables
Base.metadata.create_all(bind=engine)

app = FastAPI(title="AI Knowledge Base Generator")

# CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Ensure static dir exists
os.makedirs("static", exist_ok=True)
# Ensure data dir exists
os.makedirs("data", exist_ok=True)

# ---- Simple Clustering Logic (Fallback if no VectorDB is used) ---
def run_dbscan_clustering(db: Session):
    # Fetch all unprocessed/unclustered tickets that have issues extracted
    tickets = db.query(models.Ticket).filter(
        models.Ticket.is_processed == True,
        models.Ticket.cluster_id == None,
        models.Ticket.main_problem != None
    ).all()
    
    if not tickets:
        return {"status": "No unclustered tickets found."}
    
    texts = [t.main_problem for t in tickets]
    vectorizer = TfidfVectorizer(stop_words='english')
    X = vectorizer.fit_transform(texts)
    
    dbscan = DBSCAN(eps=0.5, min_samples=2)
    dbscan.fit(X)
    
    labels = dbscan.labels_
    
    cluster_mapping = {}
    for ticket, label in zip(tickets, labels):
        if label == -1:
            continue # Noise points are not clustered
        
        if label not in cluster_mapping:
            # Create a new cluster in Database
            new_cluster = models.Cluster(
                name=f"Auto-Cluster {label} - Need naming",
                description="Auto generated cluster from DBSCAN"
            )
            db.add(new_cluster)
            db.commit()
            db.refresh(new_cluster)
            cluster_mapping[label] = new_cluster.id
            
        ticket.cluster_id = cluster_mapping[label]
    
    db.commit()
    return {"status": "Clustering complete", "clusters_created": len(cluster_mapping)}

# ---- API Endpoints ----
@app.get("/api/ping")
def ping():
    return {"status": "ok"}

@app.post("/api/tickets", response_model=models.TicketResponse)
def ingest_ticket(ticket_in: models.TicketCreate, background_tasks: BackgroundTasks, db: Session = Depends(get_db)):
    # 1. Save Raw Ticket
    new_ticket = models.Ticket(raw_content=ticket_in.raw_content, source=ticket_in.source)
    db.add(new_ticket)
    db.commit()
    db.refresh(new_ticket)
    
    # 2. Extract issue (Simulated synchronous here, though usually done async)
    extracted = extract_issue_and_resolution(new_ticket.raw_content)
    new_ticket.main_problem = extracted.get("main_problem")
    new_ticket.resolution_steps = str(extracted.get("resolution_steps"))
    new_ticket.is_processed = True
    
    db.commit()
    db.refresh(new_ticket)
    return new_ticket

@app.post("/api/cluster")
def trigger_clustering(db: Session = Depends(get_db)):
    return run_dbscan_clustering(db)

@app.get("/api/clusters")
def get_clusters(db: Session = Depends(get_db)):
    clusters = db.query(models.Cluster).all()
    res = []
    for c in clusters:
        count = db.query(models.Ticket).filter(models.Ticket.cluster_id == c.id).count()
        res.append({
            "id": c.id,
            "name": c.name,
            "description": c.description,
            "article_generated": c.article_generated,
            "ticket_count": count
        })
    return res

@app.post("/api/generate-article/{cluster_id}")
def generate_article_endpoint(cluster_id: int, db: Session = Depends(get_db)):
    cluster = db.query(models.Cluster).filter(models.Cluster.id == cluster_id).first()
    if not cluster:
        return JSONResponse({"error": "Cluster not found"}, status_code=404)
        
    tickets = db.query(models.Ticket).filter(models.Ticket.cluster_id == cluster_id).all()
    if not tickets:
        return JSONResponse({"error": "No tickets found for this cluster"}, status_code=400)
        
    context = [{"main_problem": t.main_problem, "resolution_steps": t.resolution_steps} for t in tickets]
    
    article_data = generate_knowledge_base_article(cluster.name, context)
    
    # Check if article already exists for this cluster
    existing_article = db.query(models.Article).filter(models.Article.cluster_id == cluster_id).first()
    
    if existing_article:
        existing_article.title = article_data.get("title", existing_article.title)
        existing_article.html_content = article_data.get("html_content", "")
        article = existing_article
    else:
        article = models.Article(
            cluster_id=cluster_id,
            title=article_data.get("title", "Untitled Article"),
            html_content=article_data.get("html_content", "")
        )
        db.add(article)
    
    cluster.article_generated = True
    cluster.name = article.title # Update cluster name to article title for UX
    db.commit()
    db.refresh(article)
    
    cluster.article_id = article.id
    db.commit()
    return article

@app.get("/api/articles")
def get_articles(db: Session = Depends(get_db)):
    return db.query(models.Article).all()

@app.get("/api/articles/{article_id}/export")
def export_article_html(article_id: int, db: Session = Depends(get_db)):
    article = db.query(models.Article).filter(models.Article.id == article_id).first()
    if not article:
        return JSONResponse({"error": "Article not found"}, status_code=404)
    
    # Return exactly the generated HTML content!
    return HTMLResponse(content=article.html_content)

# Serve Frontend
app.mount("/", StaticFiles(directory="static", html=True), name="static")

if __name__ == "__main__":
    uvicorn.run("main:app", host="0.0.0.0", port=8000, reload=True)
