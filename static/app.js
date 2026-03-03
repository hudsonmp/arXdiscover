let network;
let allNodes = [];
let allEdges = [];
let labs = [];
let people = [];
let foundPapers = [];
let selectedPaperIndices = new Set();

// Initialize the application
async function init() {
    await loadData();
    initNetwork();
    setupEventListeners();
}

// Load all data from the API
async function loadData() {
    const [labsRes, peopleRes] = await Promise.all([
        fetch('/api/labs'),
        fetch('/api/people')
    ]);

    labs = await labsRes.json();
    people = await peopleRes.json();

    // Populate dropdowns
    populateLabDropdown();
    populatePeopleDropdown();
}

// Initialize the network visualization
async function initNetwork() {
    const response = await fetch('/api/graph');
    const data = await response.json();

    allNodes = data.nodes;
    allEdges = data.edges;

    console.log('Graph data loaded:', allNodes.length, 'nodes,', allEdges.length, 'edges');

    const container = document.getElementById('network');

    if (!container) {
        console.error('Network container not found!');
        return;
    }

    const nodes = new vis.DataSet(allNodes);
    const edges = new vis.DataSet(allEdges);

    const graphData = {
        nodes: nodes,
        edges: edges
    };

    const options = {
        nodes: {
            shape: 'dot',
            size: 20,
            font: {
                size: 14,
                color: '#333'
            },
            borderWidth: 2,
            borderWidthSelected: 4
        },
        edges: {
            width: 2,
            color: { color: '#848484', highlight: '#3498db' },
            smooth: {
                type: 'continuous'
            },
            font: {
                size: 11,
                color: '#666',
                background: 'white'
            }
        },
        groups: {
            lab: {
                color: { background: '#e74c3c', border: '#c0392b' },
                shape: 'box'
            },
            'PhD Student': {
                color: { background: '#3498db', border: '#2980b9' }
            },
            'Postdoc': {
                color: { background: '#9b59b6', border: '#8e44ad' }
            },
            'Professor': {
                color: { background: '#f39c12', border: '#d68910' }
            },
            'person': {
                color: { background: '#95a5a6', border: '#7f8c8d' }
            }
        },
        physics: {
            stabilization: {
                iterations: 200
            },
            barnesHut: {
                gravitationalConstant: -30000,
                springConstant: 0.001,
                springLength: 200
            }
        },
        interaction: {
            hover: true,
            tooltipDelay: 100
        }
    };

    network = new vis.Network(container, graphData, options);
    console.log('Network initialized successfully');

    // Click event to show details
    network.on('click', function(params) {
        if (params.nodes.length > 0) {
            const nodeId = params.nodes[0];
            showNodeDetails(nodeId);
        } else {
            hideDetails();
        }
    });

    // Debug: log when stabilization is done
    network.on('stabilizationIterationsDone', function() {
        console.log('Network stabilized');
    });
}

// Show details of a selected node
function showNodeDetails(nodeId) {
    const node = allNodes.find(n => n.id === nodeId);
    if (!node) return;

    const panel = document.getElementById('detailPanel');
    const nameEl = document.getElementById('detailName');
    const contentEl = document.getElementById('detailContent');

    nameEl.textContent = node.data.name;

    let html = '';

    if (node.type === 'lab') {
        html = `
            <p><strong>PI:</strong> ${node.data.pi_name || 'N/A'}</p>
            <p><strong>Institution:</strong> ${node.data.institution || 'N/A'}</p>
            ${node.data.website ? `<p><strong>Website:</strong> <a href="${node.data.website}" target="_blank">${node.data.website}</a></p>` : ''}
            ${node.data.notes ? `<p><strong>Notes:</strong> ${node.data.notes}</p>` : ''}
        `;
    } else if (node.type === 'person') {
        const statusClass = getStatusClass(node.data.contact_status);

        // Get papers for this person
        const personPapers = allEdges
            .filter(e => e.type === 'coauthor' && (e.from === node.id || e.to === node.id))
            .map(e => ({ title: e.title }))
            .filter((p, i, arr) => arr.findIndex(x => x.title === p.title) === i); // unique

        html = `
            <p><strong>Role:</strong> ${node.data.role || 'N/A'}</p>
            ${node.data.research_summary ? `<p style="background: #f0f8ff; padding: 8px; border-radius: 4px; font-size: 13px; margin: 10px 0;"><strong>Research:</strong> ${node.data.research_summary}</p>` : ''}
            ${node.data.website ? `<p><strong>Website:</strong> <a href="${node.data.website}" target="_blank">${node.data.website}</a></p>` : ''}
            ${node.data.email ? `<p><strong>Email:</strong> <a href="mailto:${node.data.email}">${node.data.email}</a></p>` : ''}
            <p><strong>Contact Status:</strong> <span class="status-badge ${statusClass}">${node.data.contact_status || 'Not Contacted'}</span></p>
            ${node.data.notes ? `<p><strong>Notes:</strong> ${node.data.notes}</p>` : ''}
            ${node.data.outreach_notes ? `<p><strong>Outreach Notes:</strong> ${node.data.outreach_notes}</p>` : ''}
            ${personPapers.length > 0 ? `
                <p style="margin-top: 10px;"><strong>Papers (${personPapers.length}):</strong></p>
                <ul style="font-size: 12px; margin-left: 15px; max-height: 150px; overflow-y: auto;">
                    ${personPapers.slice(0, 10).map(p => `<li>${p.title}</li>`).join('')}
                </ul>
            ` : ''}
            <div style="margin-top: 15px;">
                <button class="btn btn-secondary" onclick="updateContactStatus('${node.id}', ${node.data.id})">Update Contact Status</button>
            </div>
        `;
    }

    contentEl.innerHTML = html;
    panel.style.display = 'block';
}

function getStatusClass(status) {
    const statusMap = {
        'Not Contacted': 'status-not-contacted',
        'Contacted': 'status-contacted',
        'Responded': 'status-responded',
        'Meeting Scheduled': 'status-meeting'
    };
    return statusMap[status] || 'status-not-contacted';
}

function hideDetails() {
    document.getElementById('detailPanel').style.display = 'none';
}

// Update contact status
async function updateContactStatus(nodeId, personId) {
    const statuses = ['Not Contacted', 'Contacted', 'Responded', 'Meeting Scheduled'];
    const currentStatus = allNodes.find(n => n.id === nodeId).data.contact_status || 'Not Contacted';
    const currentIndex = statuses.indexOf(currentStatus);
    const newStatus = statuses[(currentIndex + 1) % statuses.length];

    const notes = prompt(`Update outreach notes for ${newStatus}:`, '');

    await fetch(`/api/people/${personId}`, {
        method: 'PUT',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
            contact_status: newStatus,
            outreach_notes: notes || undefined
        })
    });

    // Refresh the view
    await init();
    showNodeDetails(nodeId);
}

// Search functionality
function setupEventListeners() {
    document.getElementById('searchBox').addEventListener('input', function(e) {
        const searchTerm = e.target.value.toLowerCase();

        if (searchTerm === '') {
            network.fit();
            return;
        }

        const matchingNodes = allNodes.filter(node => {
            return node.label.toLowerCase().includes(searchTerm) ||
                   (node.data.notes && node.data.notes.toLowerCase().includes(searchTerm)) ||
                   (node.data.institution && node.data.institution.toLowerCase().includes(searchTerm));
        });

        if (matchingNodes.length > 0) {
            const nodeIds = matchingNodes.map(n => n.id);
            network.selectNodes(nodeIds);
            network.fit({ nodes: nodeIds, animation: true });
        }
    });
}

// Apply filters
function applyFilters() {
    const showLabs = document.querySelector('.filter-lab').checked;
    const showPeople = document.querySelector('.filter-person').checked;
    const showCoauthor = document.querySelector('.filter-coauthor').checked;
    const showAdvisor = document.querySelector('.filter-advisor').checked;

    const showNotContacted = document.querySelector('.filter-not-contacted').checked;
    const showContacted = document.querySelector('.filter-contacted').checked;
    const showResponded = document.querySelector('.filter-responded').checked;
    const showMeeting = document.querySelector('.filter-meeting').checked;

    const filteredNodes = allNodes.filter(node => {
        if (node.type === 'lab' && !showLabs) return false;
        if (node.type === 'person') {
            if (!showPeople) return false;

            const status = node.data.contact_status || 'Not Contacted';
            if (status === 'Not Contacted' && !showNotContacted) return false;
            if (status === 'Contacted' && !showContacted) return false;
            if (status === 'Responded' && !showResponded) return false;
            if (status === 'Meeting Scheduled' && !showMeeting) return false;
        }
        return true;
    });

    const filteredEdges = allEdges.filter(edge => {
        if (edge.type === 'coauthor' && !showCoauthor) return false;
        if (edge.type === 'advisor' && !showAdvisor) return false;
        return true;
    });

    network.setData({
        nodes: new vis.DataSet(filteredNodes),
        edges: new vis.DataSet(filteredEdges)
    });
}

// Modal functions
function showAddLabModal() {
    document.getElementById('labModal').classList.add('active');
}

function showAddPersonModal() {
    populateLabDropdown();
    document.getElementById('personModal').classList.add('active');
}

function showAddPaperModal() {
    populatePeopleDropdown();
    document.getElementById('paperModal').classList.add('active');
}

function showQuickImportModal() {
    document.getElementById('quickImportModal').classList.add('active');
}

async function quickImport() {
    const name = document.getElementById('quickName').value;
    const url = document.getElementById('quickUrl').value;
    const statusDiv = document.getElementById('quickImportStatus');
    const statusText = statusDiv.querySelector('p');
    const btn = document.getElementById('quickImportBtn');

    if (!name) {
        alert('Please enter a researcher name');
        return;
    }

    // Show loading state
    btn.disabled = true;
    btn.textContent = 'Importing...';
    statusDiv.style.display = 'block';
    statusText.textContent = '🔍 Searching Semantic Scholar...';

    try {
        const response = await fetch('/api/crawl/quick-import', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ name, url: url || undefined })
        });

        const data = await response.json();

        if (data.success) {
            statusText.textContent = `✓ Imported ${data.name} (${data.role}) with ${data.papers_added} papers from Semantic Scholar!`;
            statusDiv.style.background = '#d4edda';

            setTimeout(() => {
                closeModal('quickImportModal');
                document.getElementById('quickUrl').value = '';
                document.getElementById('quickName').value = '';
                statusDiv.style.display = 'none';
                statusDiv.style.background = '#f0f0f0';
                btn.disabled = false;
                btn.textContent = 'Import';
                init();
            }, 2000);
        } else {
            statusText.textContent = '✗ Error: ' + (data.error || 'Unknown error');
            statusDiv.style.background = '#f8d7da';
            btn.disabled = false;
            btn.textContent = 'Import';
        }
    } catch (error) {
        statusText.textContent = '✗ Error: ' + error.message;
        statusDiv.style.background = '#f8d7da';
        btn.disabled = false;
        btn.textContent = 'Import';
    }
}

function showImportModal() {
    populateLabDropdown();
    // Also populate import lab dropdown
    const select = document.getElementById('importLab');
    select.innerHTML = '<option value="">Select lab...</option>';
    labs.forEach(lab => {
        const option = document.createElement('option');
        option.value = lab.id;
        option.textContent = lab.name;
        select.appendChild(option);
    });

    document.getElementById('importModal').classList.add('active');
    document.getElementById('importResults').style.display = 'none';
}

function closeModal(modalId) {
    document.getElementById(modalId).classList.remove('active');
}

function populateLabDropdown() {
    const select = document.getElementById('personLab');
    select.innerHTML = '<option value="">Select lab...</option>';
    labs.forEach(lab => {
        const option = document.createElement('option');
        option.value = lab.id;
        option.textContent = lab.name;
        select.appendChild(option);
    });
}

function populatePeopleDropdown() {
    const select = document.getElementById('paperAuthors');
    select.innerHTML = '';
    people.forEach(person => {
        const option = document.createElement('option');
        option.value = person.id;
        option.textContent = `${person.name}${person.lab_name ? ' (' + person.lab_name + ')' : ''}`;
        select.appendChild(option);
    });
}

// Form submissions
document.getElementById('labForm').addEventListener('submit', async function(e) {
    e.preventDefault();

    const data = {
        name: document.getElementById('labName').value,
        pi_name: document.getElementById('labPI').value,
        institution: document.getElementById('labInstitution').value,
        website: document.getElementById('labWebsite').value,
        notes: document.getElementById('labNotes').value
    };

    await fetch('/api/labs', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify(data)
    });

    closeModal('labModal');
    this.reset();
    await init();
});

document.getElementById('personForm').addEventListener('submit', async function(e) {
    e.preventDefault();

    const data = {
        name: document.getElementById('personName').value,
        role: document.getElementById('personRole').value,
        lab_id: parseInt(document.getElementById('personLab').value) || null,
        website: document.getElementById('personWebsite').value,
        email: document.getElementById('personEmail').value,
        notes: document.getElementById('personNotes').value
    };

    await fetch('/api/people', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify(data)
    });

    closeModal('personModal');
    this.reset();
    await init();
});

document.getElementById('paperForm').addEventListener('submit', async function(e) {
    e.preventDefault();

    const authorSelect = document.getElementById('paperAuthors');
    const selectedAuthors = Array.from(authorSelect.selectedOptions).map(opt => parseInt(opt.value));

    const data = {
        title: document.getElementById('paperTitle').value,
        arxiv_id: document.getElementById('paperArxivId').value,
        url: document.getElementById('paperUrl').value,
        year: parseInt(document.getElementById('paperYear').value) || null,
        venue: document.getElementById('paperVenue').value,
        notes: document.getElementById('paperNotes').value,
        author_ids: selectedAuthors
    };

    await fetch('/api/papers', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify(data)
    });

    closeModal('paperModal');
    this.reset();
    await init();
});

// Close modals on background click
document.querySelectorAll('.modal').forEach(modal => {
    modal.addEventListener('click', function(e) {
        if (e.target === this) {
            closeModal(this.id);
        }
    });
});

// Import functionality
async function searchResearcher() {
    const name = document.getElementById('importName').value;
    if (!name) {
        alert('Please enter a researcher name');
        return;
    }

    try {
        const response = await fetch('/api/crawl/search', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ name })
        });

        const data = await response.json();

        if (data.success) {
            foundPapers = data.papers;
            displayPapers(data.papers);
            document.getElementById('importResults').style.display = 'block';
        } else {
            alert('Researcher not found in Semantic Scholar');
        }
    } catch (error) {
        alert('Error searching for researcher: ' + error.message);
    }
}

function displayPapers(papers) {
    const container = document.getElementById('papersList');
    selectedPaperIndices.clear();

    if (papers.length === 0) {
        container.innerHTML = '<p style="color: #666;">No papers found</p>';
        return;
    }

    container.innerHTML = papers.map((paper, index) => `
        <div style="margin-bottom: 15px; padding: 10px; background: #f8f9fa; border-radius: 4px;">
            <label style="cursor: pointer; display: block;">
                <input type="checkbox" class="paper-checkbox" data-index="${index}" style="margin-right: 8px;">
                <strong>${paper.title}</strong>
            </label>
            <div style="margin-left: 24px; margin-top: 5px; font-size: 13px; color: #666;">
                ${paper.year ? paper.year : ''} ${paper.venue ? '• ' + paper.venue : ''}
                ${paper.authors && paper.authors.length > 0 ? '<br>Authors: ' + paper.authors.slice(0, 3).join(', ') + (paper.authors.length > 3 ? '...' : '') : ''}
            </div>
        </div>
    `).join('');

    // Add event listeners to checkboxes
    container.querySelectorAll('.paper-checkbox').forEach(checkbox => {
        checkbox.addEventListener('change', function() {
            const index = parseInt(this.dataset.index);
            if (this.checked) {
                selectedPaperIndices.add(index);
            } else {
                selectedPaperIndices.delete(index);
            }
        });
    });
}

async function importResearcher() {
    const name = document.getElementById('importName').value;
    const profileUrl = document.getElementById('importUrl').value;
    const role = document.getElementById('importRole').value;
    const labId = document.getElementById('importLab').value;
    const notes = document.getElementById('importNotes').value;

    if (!name) {
        alert('Please enter a researcher name');
        return;
    }

    if (selectedPaperIndices.size === 0) {
        alert('Please select at least one paper');
        return;
    }

    const selectedPapers = Array.from(selectedPaperIndices).map(index => foundPapers[index]);

    try {
        const response = await fetch('/api/crawl/enrich', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({
                name,
                profile_url: profileUrl || undefined,
                role,
                lab_id: labId ? parseInt(labId) : undefined,
                selected_papers: selectedPapers,
                notes
            })
        });

        const data = await response.json();

        if (data.success) {
            alert(`Successfully imported ${data.name} with ${data.papers_added} papers!`);
            closeModal('importModal');
            document.getElementById('importName').value = '';
            document.getElementById('importUrl').value = '';
            document.getElementById('importNotes').value = '';
            await init();
        } else {
            alert('Error importing researcher: ' + (data.error || 'Unknown error'));
        }
    } catch (error) {
        alert('Error importing researcher: ' + error.message);
    }
}

// Initialize on page load
window.addEventListener('DOMContentLoaded', init);
