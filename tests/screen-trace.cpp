// Capture the four strings the firmware actually sends to the display.
// Pin the choice of exercise and prompt so that the example is reproducible.
#include "firmware/Recall64/Recall64.ino"
#include <iostream>

int main() {
    setup();
    level = 0;
    mode = COMBINED;
    gameIndex = 0;
    questionIndex = 1;
    page = PLAYING;
    for (int step = 0; step < 64; ++step) {
        renderPage();
        std::cout << oled.top << '\t' << oled.middle << '\t'
                  << oled.note << '\t' << oled.bottom << '\n';
        if (page == FEEDBACK) {
            assert(wasRight && attempts == 1);
            return 0;
        }
        const bool submit = page == QUESTION &&
            option == games[gameIndex].q[questionIndex].correct;
        handleKey(submit ? REVEAL_KEY : GO_KEY);
    }
    return 1;
}
