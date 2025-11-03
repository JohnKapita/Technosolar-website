// Google Reviews Carousel
document.addEventListener('DOMContentLoaded', function() {
    const reviewCards = document.querySelectorAll('.review-card');
    const dots = document.querySelectorAll('.dot');
    const prevBtn = document.querySelector('.prev-btn');
    const nextBtn = document.querySelector('.next-btn');
    let currentIndex = 0;

    function showReview(index) {
        // Hide all reviews
        reviewCards.forEach(card => {
            card.classList.remove('active', 'prev');
        });

        // Remove active class from all dots
        dots.forEach(dot => dot.classList.remove('active'));

        // Show current review
        reviewCards[index].classList.add('active');
        dots[index].classList.add('active');

        currentIndex = index;
    }

    function nextReview() {
        let nextIndex = (currentIndex + 1) % reviewCards.length;
        showReview(nextIndex);
    }

    function prevReview() {
        let prevIndex = (currentIndex - 1 + reviewCards.length) % reviewCards.length;
        showReview(prevIndex);
    }

    // Event listeners
    nextBtn.addEventListener('click', nextReview);
    prevBtn.addEventListener('click', prevReview);

    // Dot click events
    dots.forEach((dot, index) => {
        dot.addEventListener('click', () => {
            showReview(index);
        });
    });

    // Auto-advance every 5 seconds
    setInterval(nextReview, 5000);

    // Touch swipe functionality for mobile
    let startX = 0;
    let endX = 0;
    const reviewsContainer = document.querySelector('.review-cards');

    reviewsContainer.addEventListener('touchstart', (e) => {
        startX = e.touches[0].clientX;
    });

    reviewsContainer.addEventListener('touchend', (e) => {
        endX = e.changedTouches[0].clientX;
        handleSwipe();
    });

    function handleSwipe() {
        const swipeThreshold = 50;
        const diff = startX - endX;

        if (Math.abs(diff) > swipeThreshold) {
            if (diff > 0) {
                // Swipe left - next review
                nextReview();
            } else {
                // Swipe right - previous review
                prevReview();
            }
        }
    }

    // Keyboard navigation
    document.addEventListener('keydown', (e) => {
        if (e.key === 'ArrowLeft') {
            prevReview();
        } else if (e.key === 'ArrowRight') {
            nextReview();
        }
    });
});