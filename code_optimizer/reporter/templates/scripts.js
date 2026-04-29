function toggleIssue(issueId) {
    const details = document.getElementById(issueId + '-details');
    const toggle = document.querySelector('#' + issueId + ' .issue-toggle');
    
    if (details.classList.contains('show')) {
        details.classList.remove('show');
        toggle.textContent = '▼';
    } else {
        details.classList.add('show');
        toggle.textContent = '▲';
    }
}

document.addEventListener('DOMContentLoaded', function() {
    const criticalIssues = document.querySelectorAll('.issue-card.severity-critical');
    criticalIssues.forEach(function(card) {
        const issueId = card.id;
        toggleIssue(issueId);
    });
    
    const highIssues = document.querySelectorAll('.issue-card.severity-high');
    highIssues.forEach(function(card) {
        const issueId = card.id;
        toggleIssue(issueId);
    });
});
