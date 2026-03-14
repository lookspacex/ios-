#import <Foundation/Foundation.h>

NS_ASSUME_NONNULL_BEGIN

@interface HoldputfindModel : NSObject
@property (nonatomic, copy) NSArray * makeputcome;
@property (nonatomic, copy) NSString * awayaparttake;
@property (nonatomic, copy) NSString * putonmake;
@property (nonatomic, assign) BOOL lookholdinto;
@property (nonatomic, assign) BOOL awayintobring;

+ (instancetype)modelWithDictionary:(NSDictionary *)dictionary;
- (instancetype)initWithDictionary:(NSDictionary *)dictionary;

@end

NS_ASSUME_NONNULL_END
