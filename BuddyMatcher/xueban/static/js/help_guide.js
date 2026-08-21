function scrollToSection(event, sectionId, link) {
    event.preventDefault();
    const section = document.getElementById(sectionId);
    if (section) {
        section.scrollIntoView({ behavior: 'smooth', block: 'start' });
    }
    document.querySelectorAll('.guide-toc a').forEach(function(a) { a.classList.remove('active'); });
    link.classList.add('active');
}

// 滚动时高亮当前章节
window.addEventListener('scroll', function() {
    const sections = document.querySelectorAll('.guide-section');
    const tocLinks = document.querySelectorAll('.guide-toc a');
    let current = '';
    const offset = 120;
    sections.forEach(function(section) {
        const rect = section.getBoundingClientRect();
        if (rect.top <= offset) {
            current = section.id;
        }
    });
    if (current) {
        tocLinks.forEach(function(link) {
            link.classList.toggle('active', link.getAttribute('href') === '#' + current);
        });
    }
});
