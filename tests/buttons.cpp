// Exercise loop(), including physical key state and elapsed time in the mock.
#include "firmware/Recall64/Recall64.ino"
void tick(int mask, int milliseconds) {
    for (int i = 0; i < 4; ++i) pins[i] = !(mask & (1 << i));
    while (milliseconds--) loop();
}
int main() {
    setup();
    tick(3, 30);  // simultaneous Next and Back
    tick(1, 30);  // one finger released
    assert(page == MENU && EEPROM.commits == 0);
    tick(0, 12);
    tick(1, 100); // held key starts just one game
    assert(page == PLAYING && cursor == 0 && EEPROM.commits == 1);
    tick(0, 5);
    tick(1, 20);  // brief release should not advance the game
    assert(cursor == 0);
    tick(0, 12);
    tick(1, 20);
    assert(cursor == 1 && EEPROM.commits == 1);
    puts("Simultaneous presses, held keys, brief release and clean release passed.");
}
