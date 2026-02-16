"""
Network Graph Utilities for Plagiarism Visualization

This module creates network graphs to visualize plagiarism relationships:
- Nodes represent students
- Edges represent plagiarism pairs
- Edge thickness/color represents similarity strength
- Clusters/rings are auto-detected
"""

import networkx as nx
import plotly.graph_objects as go
from typing import List, Dict, Tuple, Set
import pandas as pd
from collections import defaultdict


def build_plagiarism_graph(results_df: pd.DataFrame, threshold: float = 0.5) -> nx.Graph:
    """
    Build a network graph from plagiarism results.
    
    Args:
        results_df: DataFrame with student1, student2, similarity_score
        threshold: Minimum similarity to include as edge
    
    Returns:
        NetworkX graph with plagiarism relationships
    """
    G = nx.Graph()
    
    # Filter by threshold
    filtered = results_df[results_df['similarity_score'] >= threshold]
    
    # Add edges for each plagiarism pair
    for _, row in filtered.iterrows():
        student1 = row['student1']
        student2 = row['student2']
        score = row['similarity_score']
        
        # Add edge with similarity as weight
        G.add_edge(student1, student2, weight=score)
    
    return G


def detect_clusters(G: nx.Graph) -> List[Set[str]]:
    """
    Detect plagiarism clusters (connected components).
    
    Args:
        G: NetworkX graph
    
    Returns:
        List of sets, each set contains student IDs in a cluster
    """
    # Find connected components
    clusters = list(nx.connected_components(G))
    
    # Sort by size (largest first)
    clusters.sort(key=len, reverse=True)
    
    return clusters


def calculate_node_metrics(G: nx.Graph) -> Dict[str, Dict]:
    """
    Calculate metrics for each node (student).
    
    Args:
        G: NetworkX graph
    
    Returns:
        Dictionary of {student_id: {'degree': int, 'avg_similarity': float}}
    """
    metrics = {}
    
    for node in G.nodes():
        # Degree = number of connections (plagiarism partners)
        degree = G.degree(node)
        
        # Average similarity with partners
        if degree > 0:
            edges = G.edges(node, data=True)
            similarities = [data['weight'] for _, _, data in edges]
            avg_sim = sum(similarities) / len(similarities)
        else:
            avg_sim = 0.0
        
        metrics[node] = {
            'degree': degree,
            'avg_similarity': avg_sim,
            'total_connections': degree
        }
    
    return metrics


def create_interactive_plot(
    G: nx.Graph,
    title: str = "Plagiarism Network Graph",
    threshold: float = 0.5
) -> go.Figure:
    """
    Create an interactive Plotly network visualization.
    
    Args:
        G: NetworkX graph
        title: Plot title
        threshold: Similarity threshold (for display)
    
    Returns:
        Plotly Figure object
    """
    # Use spring layout for positioning
    pos = nx.spring_layout(G, k=0.5, iterations=50, seed=42)
    
    # Calculate node metrics
    metrics = calculate_node_metrics(G)
    
    # Detect clusters for coloring
    clusters = detect_clusters(G)
    
    # Assign color to each node based on cluster
    node_colors = {}
    color_palette = [
        '#1f77b4', '#ff7f0e', '#2ca02c', '#d62728', '#9467bd',
        '#8c564b', '#e377c2', '#7f7f7f', '#bcbd22', '#17becf'
    ]
    
    for idx, cluster in enumerate(clusters):
        color = color_palette[idx % len(color_palette)]
        for node in cluster:
            node_colors[node] = color
    
    # Create edge traces
    edge_traces = []
    
    for edge in G.edges(data=True):
        x0, y0 = pos[edge[0]]
        x1, y1 = pos[edge[1]]
        weight = edge[2]['weight']
        
        # Edge thickness based on similarity
        width = weight * 5  # Scale for visibility
        
        # Edge color based on similarity
        if weight >= 0.8:
            color = 'rgba(214, 39, 40, 0.6)'  # Red
        elif weight >= 0.6:
            color = 'rgba(255, 127, 14, 0.6)'  # Orange
        else:
            color = 'rgba(44, 160, 44, 0.6)'  # Green
        
        edge_trace = go.Scatter(
            x=[x0, x1, None],
            y=[y0, y1, None],
            mode='lines',
            line=dict(width=width, color=color),
            hoverinfo='text',
            text=f"Similarity: {weight:.4f}",
            showlegend=False
        )
        edge_traces.append(edge_trace)
    
    # Create node trace
    node_x = []
    node_y = []
    node_text = []
    node_size = []
    node_color_list = []
    
    for node in G.nodes():
        x, y = pos[node]
        node_x.append(x)
        node_y.append(y)
        
        # Node info for hover
        metric = metrics[node]
        degree = metric['degree']
        avg_sim = metric['avg_similarity']
        
        text = f"<b>{node}</b><br>"
        text += f"Connections: {degree}<br>"
        text += f"Avg Similarity: {avg_sim:.4f}"
        node_text.append(text)
        
        # Node size based on degree (involvement)
        node_size.append(10 + degree * 5)
        
        # Node color based on cluster
        node_color_list.append(node_colors.get(node, '#999999'))
    
    node_trace = go.Scatter(
        x=node_x,
        y=node_y,
        mode='markers+text',
        text=[node for node in G.nodes()],
        textposition='top center',
        textfont=dict(size=8),
        hoverinfo='text',
        hovertext=node_text,
        marker=dict(
            size=node_size,
            color=node_color_list,
            line=dict(width=2, color='white'),
            opacity=0.9
        ),
        showlegend=False
    )
    
    # Create figure
    fig = go.Figure(data=edge_traces + [node_trace])
    
    # Update layout
    fig.update_layout(
        title=dict(
            text=f"{title}<br><sub>Threshold: {threshold} | Nodes: {len(G.nodes())} | Edges: {len(G.edges())}</sub>",
            x=0.5,
            xanchor='center'
        ),
        showlegend=False,
        hovermode='closest',
        margin=dict(b=20, l=5, r=5, t=60),
        xaxis=dict(showgrid=False, zeroline=False, showticklabels=False),
        yaxis=dict(showgrid=False, zeroline=False, showticklabels=False),
        plot_bgcolor='white',
        height=600
    )
    
    return fig


def get_cluster_summary(clusters: List[Set[str]]) -> pd.DataFrame:
    """
    Generate summary of detected clusters.
    
    Args:
        clusters: List of student ID sets
    
    Returns:
        DataFrame with cluster information
    """
    data = []
    
    for idx, cluster in enumerate(clusters, 1):
        if len(cluster) >= 2:  # Only meaningful clusters
            data.append({
                'Cluster': f"Cluster {idx}",
                'Size': len(cluster),
                'Students': ', '.join(sorted(cluster))
            })
    
    return pd.DataFrame(data)


def identify_high_risk_students(G: nx.Graph, top_n: int = 10) -> List[Tuple[str, int, float]]:
    """
    Identify students with highest plagiarism involvement.
    
    Args:
        G: NetworkX graph
        top_n: Number of top students to return
    
    Returns:
        List of (student_id, connection_count, avg_similarity) tuples
    """
    metrics = calculate_node_metrics(G)
    
    # Sort by degree (number of connections)
    sorted_students = sorted(
        metrics.items(),
        key=lambda x: (x[1]['degree'], x[1]['avg_similarity']),
        reverse=True
    )
    
    # Return top N
    result = [
        (student, data['degree'], data['avg_similarity'])
        for student, data in sorted_students[:top_n]
    ]
    
    return result


if __name__ == "__main__":
    # Test with sample data
    sample_data = {
        'student1': ['s1', 's1', 's2', 's3', 's4', 's5', 's6'],
        'student2': ['s2', 's3', 's3', 's4', 's5', 's6', 's7'],
        'similarity_score': [0.9, 0.85, 0.8, 0.75, 0.7, 0.65, 0.6]
    }
    
    df = pd.DataFrame(sample_data)
    
    # Build graph
    G = build_plagiarism_graph(df, threshold=0.6)
    print(f"✅ Graph created: {len(G.nodes())} nodes, {len(G.edges())} edges")
    
    # Detect clusters
    clusters = detect_clusters(G)
    print(f"✅ Found {len(clusters)} clusters")
    for idx, cluster in enumerate(clusters, 1):
        print(f"   Cluster {idx}: {cluster}")
    
    # High-risk students
    high_risk = identify_high_risk_students(G, top_n=5)
    print(f"✅ Top high-risk students:")
    for student, degree, avg_sim in high_risk:
        print(f"   {student}: {degree} connections, avg similarity {avg_sim:.4f}")
    
    # Create visualization
    fig = create_interactive_plot(G, threshold=0.6)
    print(f"✅ Interactive plot created")
