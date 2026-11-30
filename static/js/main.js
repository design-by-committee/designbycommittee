// Loaded as an ES module, so it runs after the page has been parsed.

const prefersReducedMotion = () => matchMedia('(prefers-reduced-motion: reduce)').matches;

initFocusLinks();
initReveal();
initCarousel();

/* In-page links: let the browser scroll (CSS handles smooth scrolling), and move focus to the target. */
function initFocusLinks() {
  for (const link of document.querySelectorAll('a[data-focus-target]')) {
    link.addEventListener('click', () => {
      const target = document.querySelector(link.hash);
      if (!target) return;
      if (!target.hasAttribute('tabindex')) target.tabIndex = -1;
      target.focus({ preventScroll: true });
    });
  }
}

/* Fade illustrations in as they scroll into view. Images load natively via loading="lazy". */
function initReveal() {
  if (prefersReducedMotion()) return;

  const observer = new IntersectionObserver((entries) => {
    for (const entry of entries) {
      if (!entry.isIntersecting) continue;
      entry.target.classList.add('is-visible');
      observer.unobserve(entry.target);
    }
  }, { rootMargin: '0px 0px -150px 0px' });

  document.querySelectorAll('.reveal').forEach((img) => observer.observe(img));
  document.documentElement.classList.add('has-reveal');
}

/* Testimonials: on small screens CSS turns them into a swipeable row; add a dot for each one to jump to it. */
function initCarousel() {
  const carousel = document.querySelector('.carousel');
  const dots = carousel?.parentElement.querySelector('.carousel__dots');
  if (!dots) return; // the page has no testimonial carousel
  const slides = [...carousel.children];
  if (slides.length < 2) return;

  const buttons = slides.map((slide, index) => {
    const button = document.createElement('button');
    button.type = 'button';
    button.setAttribute('aria-label', `Show testimonial ${index + 1} of ${slides.length}`);
    // CSS sets scroll-behavior: smooth unless the visitor prefers reduced motion
    button.addEventListener('click', () => carousel.scrollTo({ left: slide.offsetLeft }));
    dots.append(button);
    return button;
  });

  const setCurrent = (current) => {
    buttons.forEach((button, index) => button.setAttribute('aria-current', String(index === current)));
  };
  const observer = new IntersectionObserver((entries) => {
    for (const entry of entries) {
      if (entry.isIntersecting) setCurrent(slides.indexOf(entry.target));
    }
  }, { root: carousel, threshold: 0.6 });
  slides.forEach((slide) => observer.observe(slide));

  setCurrent(0);
  dots.hidden = false; // medium.css hides the dots on large screens, where the quotes sit side by side
}
