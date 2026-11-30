// Forms from Snippets → Forms (leads.models.Form), on the home page and on landing pages: posted to the page with
// fetch and handled by leads/views.py. A form is marked data-form (one step) or data-form="steps" (one step at a time,
// then a thank-you step). Runs as a module, so it is deferred and the DOM is parsed by now.

const forms = [...document.querySelectorAll('form[data-form]')];
forms.forEach(initFields);
forms.filter((form) => form.dataset.form === 'steps').forEach(initStepForm);
forms.filter((form) => form.dataset.form !== 'steps').forEach(initForm);
if (document.querySelector('input[data-packages]')) initPackageLinks();

/* Fields that need the browser's help: time zone, web addresses, dates. */
function initFields(form) {
  for (const zone of form.querySelectorAll('input[data-timezone]')) {
    zone.value = Intl.DateTimeFormat().resolvedOptions().timeZone;
  }

  // Phones' URL keyboards don't type "https://", and type="url" needs it: add it to "example.com" for the visitor
  for (const url of form.querySelectorAll('input[type="url"]')) {
    url.addEventListener('change', () => addScheme(url));
  }

  // Native date pickers take min and max but can't grey out weekends, so a weekend is flagged when it's chosen
  for (const date of form.querySelectorAll('input[type="date"]')) {
    if (date.dataset.minDays) date.min = isoDate(Number(date.dataset.minDays));
    if (date.dataset.maxDays) date.max = isoDate(Number(date.dataset.maxDays));
    if (!('weekdaysOnly' in date.dataset)) continue;
    const checkWeekday = () => {
      const day = date.valueAsDate?.getUTCDay();
      date.setCustomValidity(day === 0 || day === 6 ? 'Please choose a weekday.' : '');
    };
    date.addEventListener('input', checkWeekday);
    checkWeekday();
  }

  // Clear a field's error state as soon as the visitor changes it
  form.addEventListener('input', ({ target }) => {
    setInvalid(target.closest('[data-required-group]') || target, false);
  });
}

/* A one-step form: check the required fields, post it, show the thank-you message. */
function initForm(form) {
  const card = form.closest('.c-form') || form.parentElement;
  const errorMessage = card.querySelector('[data-form-error]');
  const submitButton = form.querySelector('[data-form-submit]');
  const thanks = card.querySelector('[data-form-thanks]');

  form.addEventListener('submit', async (event) => {
    event.preventDefault();
    form.querySelectorAll('input[type="url"]').forEach(addScheme);
    if (!checkFields(form, form, errorMessage)) return;

    if (await send(form, submitButton, errorMessage)) {
      const name = firstName(form);
      if (name) thanks.querySelector('[data-name]').textContent = `, ${name}`;
      form.hidden = true;
      thanks.hidden = false;
      thanks.querySelector('[data-form-thanks-title]').focus();
    }
  });
}

/* A form with steps (home page design): one step at a time, checked before the next, then the thank-you step. */
function initStepForm(form) {
  const container = form.closest('.form');
  const errorMessage = container.querySelector('[data-form-error]');
  const submitButton = form.querySelector('[data-form-submit]');
  const panels = [...form.querySelectorAll(':scope > section[data-step]')];
  const done = form.querySelector('[data-step-done]');
  const nav = [...container.querySelectorAll('.form__steps .step')];
  let current = 0;

  if (!done.hidden) return; // the page came back after sending without JavaScript: the thank-you step shows
  showStep(0);

  const next = () => {
    const panel = panels[current];
    panel.querySelectorAll('input[type="url"]').forEach(addScheme);
    if (!checkFields(panel, form, errorMessage, container)) return;
    showStep(current + 1);
    container.scrollIntoView();
    firstField(panels[current])?.focus();
  };
  form.querySelectorAll('[data-next-step]').forEach((button) => button.addEventListener('click', next));

  form.addEventListener('submit', async (event) => {
    event.preventDefault();
    // Enter in a field submits the form implicitly: before the last step, treat it as the step's button
    if (current < panels.length - 1) {
      next();
      return;
    }
    const panel = panels[current];
    panel.querySelectorAll('input[type="url"]').forEach(addScheme);
    if (!checkFields(panel, form, errorMessage, container)) return;

    if (await send(form, submitButton, errorMessage)) {
      done.querySelector('[data-first-name]').textContent = firstName(form) || 'stranger';
      showStep(panels.length);
      container.scrollIntoView();
      done.querySelector('[data-form-thanks-title]').focus();
    }
  });

  // Step `index` (panels.length is the thank-you step): show its panel and mark it in the step list
  function showStep(index) {
    panels.forEach((panel, i) => { panel.hidden = i !== index; });
    done.hidden = index !== panels.length;
    nav.forEach((step, i) => {
      step.classList.toggle('active', i === index);
      step.classList.toggle('complete', i < index);
      if (i === index) step.setAttribute('aria-current', 'step');
      else step.removeAttribute('aria-current');
    });
    current = index;
  }
}

/* Package buttons ("Choose Solo") pick the radio option that lists their package, and move focus to the form.
   A native hash jump would reset focus after this handler, so the scroll is done here instead. */
function initPackageLinks() {
  for (const link of document.querySelectorAll('a[data-package]')) {
    link.addEventListener('click', (event) => {
      const option = [...document.querySelectorAll('input[data-packages]')]
        .find((input) => input.dataset.packages.split(' ').includes(link.dataset.package));
      if (option && !option.checked) {
        option.checked = true;
        option.dispatchEvent(new Event('input', { bubbles: true })); // clears a "choose one" error
      }
      const target = link.hash && document.querySelector(link.hash);
      if (!target) return;
      event.preventDefault();
      target.scrollIntoView(); // honours the stylesheet's smooth scrolling and reduced-motion setting
      history.pushState(null, '', link.hash);
      if (!target.hasAttribute('tabindex')) target.tabIndex = -1;
      target.focus({ preventScroll: true });
    });
  }
}

/* Check the required fields in `root` (the form or one step). Shows the error and focuses the first problem. */
function checkFields(root, form, errorMessage, scrollTarget) {
  const invalid = [];
  for (const el of root.querySelectorAll('input[required], textarea[required], select[required]')) {
    const bad = !el.value.trim() || !el.checkValidity();
    setInvalid(el, bad);
    if (bad) invalid.push(el);
  }
  for (const group of root.querySelectorAll('[data-required-group]')) {
    const bad = !group.querySelector('input:checked');
    setInvalid(group, bad);
    if (bad) invalid.push(group.querySelector('input'));
  }
  // Optional fields that are filled in must still be valid (an email address, a weekday...)
  for (const el of root.querySelectorAll('input:not([required]):not([type="hidden"])')) {
    if (el.value.trim() && !el.checkValidity()) {
      setInvalid(el, true);
      invalid.push(el);
    }
  }
  if (!invalid.length) {
    errorMessage.textContent = '';
    return true;
  }
  const order = [...root.querySelectorAll('input, textarea, select')];
  const [first] = invalid.sort((a, b) => order.indexOf(a) - order.indexOf(b));
  // A filled-in field that's still invalid (a weekend, a time outside the hours...) explains itself
  const own = first.type !== 'checkbox' && first.type !== 'radio' && first.value.trim() && first.validationMessage;
  errorMessage.textContent = own || form.dataset.errorText;
  scrollTarget?.scrollIntoView();
  first.focus();
  return false;
}

/* Post the form. Returns true when it was received; otherwise shows an error. */
async function send(form, button, errorMessage) {
  setSending(button, true);
  try {
    const response = await fetch(form.getAttribute('action'), {
      method: 'POST',
      headers: { 'Content-Type': 'application/x-www-form-urlencoded', Accept: 'application/json' },
      body: formBody(form),
    });
    if (!response.ok) throw new Error(`Form submission failed with status ${response.status}`);
    return true;
  } catch (error) {
    console.error(error);
    setSending(button, false); // before focusing it: a disabled button can't take focus
    errorMessage.textContent = 'Something went wrong sending the form. Please try again.';
    button.focus();
    return false;
  } finally {
    setSending(button, false);
  }
}

function setInvalid(el, isInvalid) {
  if (!el || !el.classList) return;
  el.classList.toggle('invalid', isInvalid);
  if (el.matches('[data-required-group]')) return; // the group is styled; its options carry no aria-invalid
  if (!(el instanceof HTMLInputElement || el instanceof HTMLTextAreaElement || el instanceof HTMLSelectElement)) return;
  if (isInvalid) el.setAttribute('aria-invalid', 'true');
  else el.removeAttribute('aria-invalid');
}

function addScheme(url) {
  const value = url.value.trim();
  if (value && !/^[a-z][a-z\d+.-]*:\/\//i.test(value)) url.value = `https://${value}`;
}

function isoDate(days) {
  const day = new Date();
  day.setDate(day.getDate() + days);
  return day.toLocaleDateString('en-CA'); // YYYY-MM-DD in local time, which is what <input type="date"> uses
}

/* The visitor's first name, for the thank-you message: a first-name field, or the first word of a name field. */
function firstName(form) {
  const field = form.querySelector('input[autocomplete="given-name"]') || form.querySelector('input[autocomplete="name"]');
  return field ? field.value.trim().split(/\s+/)[0] : '';
}

function firstField(root) {
  return root.querySelector('input:not([type="hidden"]), textarea, select');
}

/* The form's fields plus "fill-time": whole seconds since the page opened. The server treats a missing or very short
   time as a sign of a bot (leads/spam.py); people take longer than a few seconds to fill in a form. */
function formBody(form) {
  const body = new URLSearchParams(new FormData(form));
  body.set('fill-time', String(Math.floor(performance.now() / 1000)));
  return body;
}

/* While the form is being sent: the button says "Sending…" with a spinner (small.css) and can't be pressed twice. */
function setSending(button, sending) {
  if (sending) {
    button.dataset.label = button.textContent;
    button.textContent = 'Sending…';
  } else if (button.dataset.label) {
    button.textContent = button.dataset.label;
  }
  button.disabled = sending;
  button.classList.toggle('is-sending', sending);
  button.form.setAttribute('aria-busy', String(sending));
}
